# Free sources for AI models

Model endpoints that cost nothing, plus the failover logic that makes them
usable as a *fallback* rather than a single point of failure.

This directory is deliberately two things, and neither is a harness:

- `free-models.json` + `refresh.py` — **data**: which models are free right now,
  fetched live, with the eligibility rule stated so it can be re-derived.
- the cooldown/failover code in `harness/cooldown.py` — **behaviour**: what the
  runtime does when one of those lanes says no.

Extracted from three upstream projects; see *Provenance*. What is *not* here is
the bulk of all three: workers, vendored channel packs, native binaries, proxy
and egress machinery, and the Windows `magpie.exe`. Those are harnesses for
using a free model, which is out of scope.

## The three tiers, and why the distinction matters

"Free" means three different things. Flattening them is how a catalog lies.

*Tier 1 — anonymous.* No credential at all. Only one lane qualifies.
`https://opencode.ai/inference/v1` publishes an OpenAI-compatible list and
serves free-tier models with no key. Its availability is decided by **your
network egress**, so quota is IP-scoped and can vanish without warning.

*Tier 2 — free-tier with a key.* The vendor gives an account a monthly
allowance. Ten providers here. These need a signup, but the quota is
account-scoped, which makes them *more* reliable than tier 1 — a walled IP does
not affect them.

*Tier 3 — local.* No account, no quota, no network. Needs weights and compute.

The practical consequence: tier 1 is the only one you can call with zero setup,
and it is the *least* dependable. A real fallback chain puts a keyed provider
first and the keyless lane last, not the other way round.

## Measured status (2026-12-06, from this sandbox)

| Source | Listing | Inference | Auth |
|---|---|---|---|
| `opencode.ai/inference/v1` | 200, 110 models, 11 free | **429 FreeUsageLimitError** | none |
| `openrouter.ai/api/v1` | 200, 464 models, 13 free+tools | **401 no cookie auth** | api_key |
| `integrate.api.nvidia.com/v1` | 200, 32 models | **401 Unauthorized** | api_key |

Three facts worth stating plainly, because all three contradicted what the
upstream catalogues claimed:

1. *The keyless lane is real but walled from here.* Listing returns 200;
   inference returns `429 FreeUsageLimitError`. Retried with browser UA,
   `Origin`, `Referer` and streaming — same 429. It is the egress, not the
   headers. Treat a 429 as "this exit is out of quota", never as "this model is
   gone".
2. *NVIDIA's listing is open, its inference is not.* `GET /v1/models` returns
   200 with no key. `POST /v1/chat/completions` returns 401 with no key and 403
   with a bogus one. The "keyless NVIDIA" claim in one upstream router is wrong.
3. *Every hand-maintained id list we found was already rotten.* One upstream
   router shipped two ids it called "statically verified". Against the live
   catalog: `deepseek-ai/deepseek-v3.2` → `404 page not found`,
   `qwen/qwen3-coder-480b-a35b-instruct` → `410 ... reached its end of life on
   2026-06-11`. Another claimed a `464`-model catalog with a fixed list. This is
   why `refresh.py` exists and why nothing here hardcodes model ids.

### One more thing the probes found

Cloudflare sits in front of `opencode.ai` and **rejects urllib's default
User-Agent** with `403 error code: 1010` before the request reaches the API.
`izgiv`'s `harness/transport.py` already sends a browser UA, so it is unaffected
— but a plain `urllib.request.urlopen(...)` probe, or a new provider added
without a UA, will look like "the lane is down" when it is only the header.
`refresh.py` sets one for exactly this reason.

## Refresh the catalog

```
python3 free-sources/refresh.py           # rewrite free-models.json
python3 free-sources/refresh.py --check    # report only, exit 1 on failure
```

The eligibility rule for OpenRouter is four conditions, and all four matter:

```python
pricing.prompt == 0 and pricing.completion == 0      # actually free
and "tools" in supported_parameters                  # can drive this agent
and context_length > 0                               # usable window
and id != "openrouter/free"                          # a alias, not a model
```

`pricing == 0` alone admits embedding and image models that cannot hold a
conversation. Requiring `tools` is what makes an entry a drop-in replacement
for a paid chat provider, which is the only reason the list exists.

## The failover behaviour

`harness/cooldown.py` exists because of a specific defect: a walled free lane
used to be retried in full on **every turn**. The turn still succeeded via
fallback, so it looked fine, but every request paid the failing round-trip
first — 22.9 s against 7.9 s measured below.

Two rules, both taken from the upstream routers and both load-bearing:

**Classify before cooling.** A quota window and a dead key need different
durations. `quota` and `auth` cool for 600 s (a quota window outlasts a turn; a
bad key only clears when a human edits `.env`). `transient` cools for 30 s.
Retrying a 429 inside a turn just spends the wall clock, so a classified
`quota`/`auth` failure breaks out of the retry loop immediately.

**Never cool the last candidate.** If every provider is cooling, they are all
still tried rather than refusing the turn. That is the difference between "this
provider is walled" and "there is nothing to try".

Measured, with the walled lane forced first in the chain:

```
turn 1  total=22.9s   opencode FAIL 0.27s   custom ok 22.67s
turn 2  total=12.1s   custom ok 12.07s
turn 3  total= 7.9s   custom ok  7.95s
```

Turn 1 pays the 429. Turns 2 and 3 skip the walled lane entirely — it is never
contacted. That is the whole point: a bad lane costs one discovery, not a tax on
every request.

Also fixed along the way: a `connection refused` to a local server was retried
`MODEL_RETRIES` times per turn even though nothing would start listening between
attempts. It is now classified and cooled like any other hopeless failure.

## Wiring a lane in

All tiers speak the OpenAI wire, so no code is needed — only `.env`:

```ini
# keyless lane (opencode): no key at all
MODEL_PROVIDERS=opencode
# free-tier with a key
MODEL_PROVIDERS=custom
CUSTOM_BASE=https://integrate.api.nvidia.com/v1
CUSTOM_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
CUSTOM_KEY=...
```

A chain is a comma-separated list, tried left to right, with cooldowns applied:

```ini
MODEL_PROVIDERS=custom,opencode,ollama
```

Recommended order — most reliable and most independent first:

1. `custom` / `gemini` / `nvidia_nim` — keyed, account-scoped quota
2. `opencode` — keyless, but egress-walled
3. `ollama` — local, needs weights

Putting the keyless lane *after* a keyed one means a turn only reaches the wall
when the keyed providers have already failed, which is exactly when a wall is
worth paying for.

## Built-in provider presets

`harness/config.py` now ships these names, so `.env` can refer to them directly:

- `opencode` — keyless, `https://opencode.ai/inference/v1`
- `nvidia_nim` — `NVIDIA_NIM_API_KEY`, `https://integrate.api.nvidia.com/v1`
- `kilo` — `KILO_API_KEY`, `https://ai-gateway.kilo.ai/api/v1`
- `cloudflare` — `CLOUDFLARE_API_TOKEN`, Workers AI
- `lmstudio` / `llamacpp` — keyless local, ports 1234 / 8080
- `gemini`, `openrouter`, `anthropic`, `openai`, `deepseek`, `ollama`

`config.keyless()` lists which of these may be present with no credential.
Previously only `ollama` and `custom` survived that filter, so adding a keyless
lane would have silently disappeared from the chain — the kind of bug that
presents as "the free source does nothing".

## Provenance and licensing

- [`Ebony-Vinyl/dsh-our-free-model`](https://github.com/Ebony-Vinyl/dsh-our-free-model)
  (MIT) — the keyless lane concept, its base URL, the free-id classification
  rule, and capability numbers derived from [models.dev](https://github.com/anomalyco/models.dev) (MIT).
- [`JuwanXu/dsh-free-router`](https://github.com/JuwanXu/dsh-free-router) (MIT) —
  the OpenRouter/NVIDIA catalog-eligibility rules and the crypto-price predicate.
- [`ADkun/dsh-free-auto`](https://github.com/ADkun/dsh-free-auto) (MIT) — the
  routing policy: switch codes, cooldown durations, retry budget, the
  never-switch-mid-stream rule, and the "never cool the last candidate" idea.

Not taken from any of them: the plugin runtime, the Cloudflare worker, the
vendored `channel-pack` (ten account channels), the DSH host adapter, the
egress/proxy machinery, the native bundles, or `magpie.exe`.

`free-models.json` is a point-in-time capture. Every id list we examined had
already rotted by the time we read it. Re-fetch before trusting it.
