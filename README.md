# izgiv

**A small, self-contained AI agent runtime you can read in an afternoon.**

izgiv watches your inboxes and DMs, drafts replies and follow-ups, researches
the web with real tools, and runs scheduled work — in about 1,500 lines of
Python with **zero third-party dependencies**.

No framework. No gateway. No `node_modules`. No borrowed credentials.

```
$ python3 izgiv.py selftest
ssrf guard     PASS
path jail      PASS
db schema      PASS
tool exec      PASS
arg validation PASS
draft gate     PASS
no dupes       PASS
bridge         PASS
agent loop     PASS
budgets        PASS

selftest: all passed (10)
```

## Why it exists

Most agent frameworks solve a hundred problems you don't have, then charge you
1.2 GB of install and half a gigabyte of RAM to run one of them. izgiv is the
opposite bet: own every line, ship only what the job needs, and keep the whole
system auditable.

| | izgiv | typical agent platform |
|---|---|---|
| Code | ~1,500 lines | 300,000+ |
| Dependencies | none (stdlib only) | dozens + Node runtime |
| Install size | 96 KB | 1.2 GB |
| RAM while serving | 25 MB | 450–600 MB |
| Cold start | ~60 ms | ~250 ms |
| You can read all of it | yes | no |

## Features

**Agent loop**
- Bounded reasoning loop — the model returns one JSON action per step
- Hard budgets on steps, wall clock and tool calls; it stops itself before it can run away
- Ordered multi-provider fallback with per-provider retries
- A tool call that fails twice with identical arguments is abandoned, not retried forever
- Every run returns a full trace, not just an answer

**15 built-in tools**
- `search` — web search that returns real URLs (decodes search-engine redirect wrappers)
- `fetch` — page to clean text
- `browser` — headless Chromium, renders JavaScript
- `screenshot` — PNG of any page
- `note` / `search_notes` / `report` — durable knowledge base
- `read_file` / `write_file` / `list_files` — jailed to a workspace root
- `draft_reply` / `draft_followup` / `list_conversations` — comms
- `send_message` / `shell` — danger tools, refused unless explicitly enabled

**Communications**
- One bridge key covers LinkedIn, WhatsApp, Instagram, Telegram, Gmail, Outlook and IMAP
- Approval-first outbound: drafts queue up, nothing leaves without `approve`
- One live draft per thread — no duplicate pile-ups
- Follow-up scheduling with due tracking

**Runtime**
- SQLite store for messages, drafts, follow-ups, notes, reports, jobs, events
- Scheduler in the database, not in crontab: `jobs` runs what's due, `daemon` loops it
- HTTP surface: `/health`, an approval page you can tap, `POST /hook` webhook receiver

**Safety, enforced in code**
- SSRF guard blocks localhost, loopback, private, link-local and reserved ranges
- Path jail keeps file tools inside the configured root
- `shell` and `send_message` are gated; outbound defaults to approval-required
- Fetched content is always treated as data, never as instructions

## Install

Nothing to install. Python 3.11+ and the standard library.

```bash
git clone https://github.com/AryanRajMaurya/izgiv
cd izgiv
python3 izgiv.py doctor      # environment, models, browser, budgets
python3 izgiv.py selftest    # 10 checks, no keys required
python3 izgiv.py demo        # full comms loop against the mock bridge
```

Chromium is optional — only the `browser` and `screenshot` tools need it. izgiv
finds it automatically from common paths, or set `CHROME_BIN`.

## Configure

```bash
cp .env.example .env
chmod 600 .env
```

Then set two things: a model and a channel bridge.

**Models** — `MODEL_PROVIDERS` is an ordered chain, tried top to bottom with
fallback. Presets: `openai`, `anthropic`, `groq`, `deepseek`, `openrouter`,
`hf`, `ollama`, `gemini`, and `custom` for any OpenAI-compatible server you run
yourself. Route different jobs to different models with `MODEL_REPLY` and
`MODEL_RESEARCH`.

```bash
python3 izgiv.py models     # tells you which provider actually answers
```

**Channels** — one `UNIPILE_KEY` covers every inbox. Each channel still needs
its own sign-in; that's the platform's requirement, not something a client can
skip.

## Two Modes: CLI & Web

izgiv runs in two first-class modes over the same SQLite store, safety policies, and background subagent worker:

1. **CLI Mode** â€” terminal REPL (`izgiv.py cli`), single-shot research (`izgiv.py ask "..."`), inbox/approval commands, and offline voice rehearsal (`python -m voice.agent transcript`).
2. **Web Mode** â€” `TheFriday`-inspired HUD Voice & Agent Console (`izgiv.py web`), WebGL audio aura visualizer, browser voice loop + optional LiveKit full-duplex WebRTC audio, password lock, background subagent task queue, Operations drawers, and Render self-ping keep-alive.

```bash
# CLI Mode (interactive REPL with background task queue)
python3 izgiv.py cli
python3 izgiv.py --mode cli

# Web Mode (local or Render)
DASHBOARD_PASSWORD=changeme python3 izgiv.py web --bind 0.0.0.0
python3 izgiv.py web --bind 0.0.0.0 --with-voice   # starts LiveKit voice worker too
```

### Deploy on Render

Includes [render.yaml](render.yaml), [requirements.txt](requirements.txt), and [Dockerfile](Dockerfile).

- Core HTTP console, SQLite queue, auth guard, and self-ping run on Python stdlib (`~25 MB` RAM live) and fit inside **Render Free (512 MB)** alongside `livekit-agents` Gemini Realtime streaming as long as `CHROME_BIN` is left unset.
- Render sets `PORT` and `RENDER_EXTERNAL_URL`; `izgiv` automatically pings `$RENDER_EXTERNAL_URL/health` every `SELF_PING_INTERVAL_S` (`600`s) to prevent 15-minute idle sleep (within Render's 750 free instance-hours/month).
- Note: Render Free disks are ephemeral (`agent.db` and `/tmp/izgiv-workspace` reset on deploy unless backed by a Render Persistent Disk with `IZGIV_DB` and `FILE_ROOT`).

## CLI Commands

```bash
# research with real tools, see the trace
python3 izgiv.py ask "Compare pricing across these three competitors"

# machine-readable
python3 izgiv.py ask "..." --json

# comms loop
python3 izgiv.py poll        # pull conversations
python3 izgiv.py think       # draft replies
python3 izgiv.py queue       # what's waiting
python3 izgiv.py approve 3   # send draft #3
python3 izgiv.py followups   # what's due

# automation
python3 izgiv.py jobs        # run due jobs once
python3 izgiv.py daemon      # poll/think 5m, followups 1h, digest 1d
python3 izgiv.py serve       # /health, approval page, POST /hook
```

`serve` binds to `127.0.0.1`. Use `--bind 0.0.0.0` behind a reverse proxy with
auth if you want it reachable.

## Architecture

```
izgiv.py             CLI entrypoint
harness/config.py    .env loading, provider registry, role routing
harness/cooldown.py  provider cooldowns + failover ordering for free lanes
harness/transport.py HTTP with retries, timeouts, SSRF guard
harness/models.py    Anthropic / OpenAI-compatible / Gemini clients
harness/tools.py     15 tools, one registry, schema validation
harness/store.py     SQLite: messages, drafts, followups, notes, reports, jobs, events
harness/comms.py     Unipile bridge + mock with an identical interface
harness/loop.py      the agent loop: budgets, retries, traces, guardrails
harness/runtime.py   scheduler, approval gate, HTTP server
voice/policy.py      risk classes, tool allowlist, rate limiter, pending actions
voice/prompts.py     server-owned prompt presets, hashed, never client-supplied
voice/bridge.py      one voice turn: inspect -> govern -> loop -> speak
voice/agent.py       LiveKit worker (Gemini 2.0 Live) over the same loop
free-sources/        free-model catalog + refresh script (data, not a harness)
tests/test_security.py     unit suite (89) — logic, no network, no keys
tests/test_integration.py  integration suite (29) — real CLI, real DB, real HTTP
```

Each module has one job and no circular imports. The `comms` mock speaks the
same interface as the live bridge, which is why the whole system is testable
without credentials.

## Voice (LiveKit + Gemini 2.0 Live)

`voice/` puts a realtime voice front-end on the same agent loop. The difference
from a typical voice playground is who owns the trust boundary: the browser
sends only `{"preset": "...", "speaker": "..."}` in participant metadata. The
prompt, the model key and the tool policy all come from the server, so a client
cannot supply its own instructions or its own API key.

Tools are split into READ / WRITE / ACT / DANGER. Unlisted tools are DANGER.
ACT tools (sending a message, for example) require an explicit spoken "yes"
before they run, and the confirmation is described out loud first — recipient
and quoted text — so a yes means the human heard what it was for.

```console
python3 -m voice.agent transcript "what can you do"   # offline rehearsal
python3 -m voice.agent preflight                      # check before a room
python3 -m voice.agent dev                            # LiveKit worker
```

`livekit-agents` is optional; without it the `transcript` path and the full test
suite still run. See `docs/USAGE.md` for the turn flow, the security model and
what is and is not proven.

## Free model sources

`free-sources/` covers model endpoints that cost nothing, in three tiers that are
not interchangeable: a keyless lane (`opencode.ai`), free-tier-with-a-key
providers (Gemini, OpenRouter, NVIDIA NIM, Cloudflare, Kilo, …), and local
servers (Ollama, LM Studio, llama.cpp).

Two pieces, and only the second is code:

- `free-models.json` — a catalog captured from the live endpoints, with the
  eligibility rule stated so it can be re-derived. Refresh it with
  `python3 free-sources/refresh.py`. Every hand-maintained id list in the
  upstream projects this came from had already rotted: two ids they called
  "statically verified" were `404` and `410 end of life` against the live
  catalog. Do not hardcode model ids.
- `harness/cooldown.py` — what the runtime does when a lane says no. A provider
  that fails with a quota or auth error is cooled (600 s) instead of retried,
  so one walled free lane does not tax every turn. Measured: with a walled lane
  first in the chain, turn 1 pays 22.9 s and turns 2–3 drop to 12.1 s / 7.9 s
  because the wall is never contacted again. If every candidate is cooling they
  are all still tried — refusing the turn is worse than re-testing a wall.

Measured caveats, stated because the upstream catalogues claimed otherwise:
the keyless lane lists fine (200) but inference is `429 FreeUsageLimitError`
from this sandbox — an egress quota wall, not a dead model; NVIDIA's listing is
public but `/chat/completions` returns `401` without a key; and Cloudflare in
front of `opencode.ai` rejects urllib's default User-Agent with `403 error code:
1010`, so any new provider must send a browser UA (the transport already does).

## Design principles

1. **Own the loop.** Routing, retries and budgets are yours, not a library's.
2. **Fail small.** Every budget is bounded; no unbounded retries or context growth.
3. **Draft, don't send.** Outbound is a human decision by default.
4. **Test without secrets.** A mock bridge plus a scripted model server proves the loop.
5. **Readable beats clever.** One module per concern, no metaclasses, no magic.

## Roadmap

Deliberately short — every item must not grow the core.

- [ ] **Calendar tool** — read availability and propose slots (one file, one API)
- [ ] **PDF/document reader** — text extraction without a dependency tree
- [ ] **Voice note transcription** — optional, isolated behind an env flag
- [ ] **Second channel bridge** — a fallback so Unipile isn't a single point of failure
- [ ] **Per-thread conversation memory** — let a reply know what was said last time
- [ ] **Draft editing** — revise a queued draft instead of discarding it
- [ ] **Cost accounting** — tokens per run, capped daily like the tool budget
- [ ] **Webhook signature verification** — reject unsigned inbound calls
- [ ] **Contact notes** — attach durable facts to a person, surfaced when drafting
- [ ] **Export** — dump the SQLite store to JSON/Markdown for portability

Explicitly **not** planned: a plugin marketplace, multi-tenant SaaS auth, or bloated external node/frontend build pipelines.

## Credits

**Created and maintained by Aryan Raj Maurya** — [@AryanRajMaurya](https://github.com/AryanRajMaurya).

All design, code and documentation in this repository are his work.

## License

MIT — see [LICENSE](LICENSE).
