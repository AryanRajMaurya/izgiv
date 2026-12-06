# Free sources for AI models

A standalone reference to model endpoints that do not cost money, so `izgiv` can
fall back to something when a paid provider is unavailable or a key has no
credit. This directory is **data and documentation only** — it is not the
harness, it does not wire anything into the runtime, and nothing here changes
how `izgiv` behaves today.

Derived from [`Ebony-Vinyl/dsh-our-free-model`](https://github.com/Ebony-Vinyl/dsh-our-free-model)
(see *Provenance* at the bottom), stripped of the plugin, the worker, the
vendored channel pack and the DSH host adapter. What is kept is the part that
answers one question: **which models can I call without an API key, and where?**

## 1. The keyless lane (no account, no key)

The only genuinely free source in the upstream project is the anonymous lane on
`opencode.ai`. It publishes an OpenAI-compatible model list and serves free-tier
models without a per-user credential.

```
Base URL   https://opencode.ai/inference/v1
Wire       OpenAI chat completions
Auth       none
List       GET /models      -> 110 ids, 12 of them free-tier
```

`free-models.json` in this directory is the captured catalog, fetched
2026-12-06. The 12 free ids:

- `big-pickle` — 200k ctx / 32k out, reasoning, tools
- `deepseek-v4.1-flash-free` — 200k / 32k, reasoning, tools
- `flint-40b-free` — 262k / 65k, reasoning, tools
- `hy4-flash-free` — 1M / 65k, reasoning, tools
- `iceman-free` — 262k / 131k, reasoning, tools
- `jev-1.13-free` — 64k, no reasoning, **no tools**
- `mimo-v2.6-flash-free` — 200k / 32k, reasoning, tools, thinking cannot be disabled
- `nemotron-3.5-lightning-free` — 262k / 262k, reasoning, tools
- `nemotron-3.5-super-vl-free` — 1M / 131k, reasoning, tools
- `seaglass-alpha-free` — 1M / 131k, reasoning, tools
- `subq-savant-1.4-free` — 4M / 4M, reasoning, tools
- `tinsel-alpha-free` — 1M / 524k, vision, reasoning, tools

### The catch, measured

Listing works from here. **Inference does not.** All three ids I probed
(`big-pickle`, `deepseek-v4.1-flash-free`, `nemotron-3.5-super-vl-free`)
returned:

```
HTTP 429
{"type":"error","error":{"type":"FreeUsageLimitError",
 "message":"Free usage limit reached. Free models work in OpenCode
 (https://opencode.ai); subscribe to OpenCode Go to keep going..."}}
```

This is not a bug in the extraction. The upstream project says the same thing at
length: availability is decided by **your machine's network egress**, and a
quota window opened on one exit is a wall that changing model, session or
user-agent does not move. Its own docs record a local "lane gate" that refuses
before making the request once a 429 has been seen, precisely so it does not
keep feeding the wall.

Practical reading: this lane is worth trying from a residential or otherwise
unflagged IP, and worth *not* building a production dependency on. Treat a 429
as "this exit is out of quota", not "this model is gone". Some ids are also
region-gated upstream (`beam`, `crouton`, `pulse`, `muse-spark`).

### Request shape

OpenAI-compatible, so `izgiv`'s existing `custom` provider can point at it
without new code:

```
MODEL_PROVIDERS=custom
CUSTOM_BASE=https://opencode.ai/inference/v1
CUSTOM_MODEL=deepseek-v4.1-flash-free
```

There is no `CUSTOM_KEY`. Whether that works depends on the egress, per above.

## 2. Free-tier with a key

Ten providers where the *tier* is free but you still register for a credential.
These are ordinary API keys, not anonymous access — useful when the keyless lane
is walled, because the quota is attached to the account rather than the IP.

- **Google Gemini** — `GEMINI_API_KEY` — https://aistudio.google.com/apikey
  — `https://generativelanguage.googleapis.com/v1beta/openai`, generous free tier
- **OpenRouter** — `OPENROUTER_API_KEY` — https://openrouter.ai/keys
  — `https://openrouter.ai/api/v1`, has an `openrouter/free` slug
- **NVIDIA NIM** — `NVIDIA_NIM_API_KEY` — https://build.nvidia.com/settings/api-keys
  — `https://integrate.api.nvidia.com/v1`, free credits
- **Cloudflare Workers AI** — `CLOUDFLARE_API_TOKEN` — https://dash.cloudflare.com/profile/api-tokens
  — `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1`
- **BytePlus Ark** — `BYTEPLUS_API_KEY` — https://console.byteplus.com/ark
  — `https://ark.ap-southeast.bytepluses.com/api/coding/v3`, free credits for new accounts
- **Kilo.ai** — `KILO_API_KEY` — https://app.kilo.ai
  — `https://ai-gateway.kilo.ai/api/v1`, `kilo-auto/free` slug
- **Kimchi** — `KIMCHI_API_KEY` — https://app.kimchi.dev
  — `https://llm.kimchi.dev/openai/v1`
- **Ollama Cloud** — `OLLAMA_API_KEY` — https://ollama.com/settings/keys
  — `https://ollama.com/v1`
- **BazaarLink** — `BAZAARLINK_API_KEY` — https://bazaarlink.ai
  — `https://bazaarlink.ai/api/v1`, `auto:free` slug
- **OpenCode Zen** — `OPENCODE_API_KEY` — https://opencode.ai/auth
  — `https://opencode.ai/zen/v1`

## 3. Local, no key, no network

Three OpenAI-compatible local servers. Free in the sense that matters: no
account, no quota, no egress dependency. They need the machine to have the
weights and the compute.

- **Ollama** — `http://localhost:11434/v1`
- **LM Studio** — `http://localhost:1234/v1`
- **llama.cpp** — `http://localhost:8080/v1`

`izgiv` already knows the `ollama` provider name. None of these are installed on
this sandbox — `localhost:11434` refuses connections here.

## How this maps onto `izgiv`

Nothing needs to change to use section 2 or 3: they are all OpenAI-compatible,
and `harness/models.py` already speaks that wire through the `custom` provider
(or `ollama` for the local one). Section 1 is the same wire with no key.

A sane fallback order, cheapest and most independent first:

1. local (`ollama`) — no quota, no network, but needs weights
2. keyless lane (`custom` → `opencode.ai/inference/v1`) — no signup, egress-dependent
3. free-tier with key (`gemini`, `openrouter`, `nvidia_nim`, …) — account-scoped quota
4. paid (`anthropic`, `openai`, `deepseek`, …) — the reliable floor

`izgiv`'s `MODEL_PROVIDERS` is already an ordered chain with fallback on
failure, so that list can be expressed directly.

## Provenance and licensing

Upstream: `Ebony-Vinyl/dsh-our-free-model`, MIT.

Taken: the free-lane concept, the upstream base URL, the free-id classification
rule (an id is free if it carries a `free` marker or is one of the lane's
long-standing free ids), and the capability numbers — which the upstream derives
from [models.dev](https://github.com/anomalyco/models.dev) (MIT), the same source
the official OpenCode CLI uses.

Not taken: the plugin runtime, the Cloudflare worker, the vendored
`channel-pack` (ten account channels: LobsterAI, Qoder, TRAE, Cline, Loomy,
Raccoon, MiniMax Code, ZCode, Gemini), the DSH host adapter, the egress/proxy
machinery, the native bundle, and the `magpie` binary. None of that is a "free
source for AI" — it is a harness for using one, which is explicitly out of scope
here.

The catalog in `free-models.json` is a point-in-time capture. The lane churns:
ids appear and retire, and the upstream keeps old spellings classified so a
rename does not drop a row. Re-fetch before trusting it.
