# izgiv voice — usage guide

## 1. What this is

`izgiv` is a standard-library-only Python agent runtime: a bounded tool loop, provider fallback, budgets, a SQLite ledger, and approval-gated outbound messaging. `voice/` is a thin front-end that turns a spoken utterance into one `loop.run()` call and the result back into speakable text. It is the reworked successor to Friday 2.0, which took the system prompt and the model API key from the browser via LiveKit participant metadata; here the prompt is server-owned code, the key comes from the environment, and every tool carries a risk class the microphone cannot override.

Nothing in the offline path needs an API key or an audio stack. Only the LiveKit worker needs `livekit-agents`.

## 2. Quickstart

Run from the repository root. Verify the build before configuring anything.

```console
$ python3 izgiv.py doctor
izgiv 1.0.0
python      3.13.5
config      /data/workspace/friday-2.0/izgiv-friday/.env (present)
database    /data/workspace/friday-2.0/izgiv-friday/agent.db
bridge      MOCK
models      custom
chromium    /var/local/agc/cache/ms-playwright/chromium-1255/chrome-linux64/chrome
tools       browser, draft_followup, draft_reply, fetch, list_conversations, list_files, note, read_file, report, screenshot, search, search_notes, send_message, shell, write_file
budgets     steps=8 seconds=180 toolcalls=16
outbound    approval required
shell       disabled
```

`doctor` is a report, not a check: it exits 0 even when `models` says `NONE`. Read the `models`, `outbound`, and `shell` lines.

```console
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

Ten checks, no keys required, about 50 ms. It drives the real loop against a scripted model, so a failure here is a code defect, not a configuration problem.

```console
$ python3 tests/test_security.py
...
Ran 58 tests in 1.559s

OK
```

Then a real turn, which does need a model key:

```console
$ python3 izgiv.py ask "Reply with the single word: ready"
[1] answer

ready

1 steps, 0 tool calls, 56.2s, via custom
```

For the voice path, use the transcript rehearsal (still no LiveKit):

```console
$ python3 -m voice.agent transcript "what can you do"
you> what can you do
friday> I can search the web and read pages, save findings to a local knowledge base and search them, draft or schedule replies in your inbox once you approve them, and write up results as a report. I can't send messages without you confirming out loud, and I don't run commands or drive a browser.
```

Multiple utterances are separate turns, in order:

```console
$ python3 -m voice.agent transcript "what can you do" "say the word alpha"
you> what can you do
friday> I can search the web, read pages, take notes, and draft replies for you, though sending anything needs your spoken go-ahead. ...

you> say the word alpha
friday> Alpha.
```

If that last command prints `I couldn't finish that. no model configured: set a provider key in .env`, go to section 3.

## 3. Configuration

`.env` sits next to `izgiv.py`; the loader is `harness/config.py:load()`. Precedence is: built-in `DEFAULTS` < `.env` < explicit process environment. Conventional names (`OPENAI_API_KEY`, `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY`, and so on) are mapped onto provider slots automatically.

### Models

| Variable | Default | What it does / what breaks if wrong |
|---|---|---|
| `MODEL_PROVIDERS` | `openai,anthropic,groq,deepseek,openrouter,hf,ollama,gemini,custom` | Ordered fallback chain. Entries without a key survive only if listed in `config.keyless()` (`ollama`, `lmstudio`, `llamacpp`, `opencode`, `custom`). A name not in this list is skipped even if its key is set. |
| `MODEL_RESEARCH` | `auto` | Preferred provider for research/voice turns. Moves that name to the front of the chain. Set to a name absent from `MODEL_PROVIDERS` and it is ignored. |
| `MODEL_REPLY` | `auto` | Same, for `think` (reply drafting). |
| `CUSTOM_BASE` | empty | OpenAI-compatible base URL, must include the version segment (`.../v1`). Wrong value: 404 from `/chat/completions`. |
| `CUSTOM_MODEL` | empty | Model id sent to that endpoint. Empty means the server's default. Wrong value: provider 400/404. |
| `CUSTOM_KEY` | empty | Bearer token. `custom` is the one provider allowed through with no key, which is correct for a local server and a silent misconfiguration against a hosted one. |
| `LLM_BASE` / `LLM_MODEL` / `LLM_PROVIDER` / `LLM_KEY` | Anthropic defaults, empty key | If `LLM_KEY` is set it *replaces* the whole chain with a single `fixed` provider. Set it by accident and every other provider is ignored. |
| `MODEL_RETRIES` | `2` | Retries per provider on transport failure. Each retry of a prose reply costs one extra call. |

`doctor` prints the resolved chain. `python3 izgiv.py models` probes it live (not run here).

### Budgets

| Variable | Default | In the shipped `.env` | Effect |
|---|---|---|---|
| `MAX_STEPS` | `8` | 8 | Loop iterations before `step budget exhausted without an answer`. |
| `MAX_SECONDS` | `180` | 180 | Wall clock per run before `time budget exhausted`. |
| `MAX_TOOL_CALLS` | `16` | 16 | Tool executions per run before `tool-call budget exhausted`. |
| `RESULT_CHARS` | `4000` | 4000 | Tool output is truncated to this before entering the prompt. |
| `VOICE_MAX_STEPS` | `6` (code default) | 4 | Per-turn step cap for voice. |
| `VOICE_MAX_TOOL_CALLS` | `6` (code default) | 4 | Per-turn tool cap for voice. |
| `VOICE_MAX_SECONDS` | `75` (code default) | 150 | Per-turn wall clock for voice. |

Voice budgets are separate from text budgets on purpose: a spoken turn should fail fast and say so rather than hold the microphone open for three minutes.

### Safety switches

| Variable | Default | Effect |
|---|---|---|
| `AUTO_SEND` | `0` | `1` lets `send_message` fire without approval. **Voice mode refuses to boot with `1`.** |
| `ALLOW_SHELL` | `0` | `1` enables the `shell` tool. **Voice mode refuses to boot with `1`.** |
| `MOCK` | `0` | `1` forces the in-memory `MockBridge` regardless of `UNIPILE_KEY`. |
| `FILE_ROOT` | `.` | Jail root for `read_file`/`write_file`/`list_files`. Relative paths resolve against it; anything resolving outside it is refused. |
| `UNIPILE_BASE` / `UNIPILE_KEY` | hosted base, empty | Comms channel. No key means the mock bridge, which is why `doctor` says `bridge MOCK`. |

### LiveKit worker

| Variable | Default | Effect |
|---|---|---|
| `LIVEKIT_URL` | none | `wss://` project URL. Required by `preflight` and `dev`/`start`. |
| `LIVEKIT_API_KEY` | none | Worker credentials. Required. |
| `LIVEKIT_API_SECRET` | none | Worker credentials. Required. |
| `GOOGLE_API_KEY` | none | Only for the realtime speech model in `entrypoint()` (`google.beta.realtime.RealtimeModel`). The agent's own text model still comes from the provider chain. |

`preflight` checks exactly these three plus `govern_tools` plus a non-empty model chain.

## 4. Running the voice assistant

### Offline rehearsal (works here)

```console
$ python3 -m voice.agent transcript "utterance one" "utterance two"
```

Each argument is one turn. A single argument that names an existing file is read as one utterance per line; with no arguments it runs a built-in three-line script. It loads `.env`, enforces `govern_tools`, builds a `RateLimiter(capacity=8, refill_per_s=0.5)`, and calls `bridge.turn()` per line. It prints `you>` / `friday>` pairs and exits 0. `-h` prints the module docstring.

Exit codes: `0` normal, `2` refused to start (danger switch open), `1` when the turn produced a model error.

### LiveKit worker

`livekit-agents` is not installed in the default environment, so the worker is an optional dependency. It **was** installed into a throwaway venv on 2026-12-06 (`livekit-agents[google]` 1.9.1) to exercise the wiring; that install is not part of the repo and the test suite does not need it.

Behaviour without the package:

```console
$ python3 -m voice.agent dev
REFUSING TO START: missing LiveKit env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET
$ echo $?
2
```

With the three variables set but the package absent:

```console
$ python3 -m voice.agent dev
livekit-agents is not installed. Install it with:
    pip install 'livekit-agents[google]'
or run `python -m voice.agent transcript` to rehearse offline.
$ echo $?
3
```

Install:

```console
pip install 'livekit-agents[google]'
```

Then, with `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` and a model key set:

```console
python3 -m voice.agent preflight     # must print "preflight: ok"
python3 -m voice.agent dev           # dev mode
python3 -m voice.agent start         # production worker
```

**What was actually verified** against 1.9.1 in that venv:

- every import in `entrypoint()` resolves;
- `AgentSession(turn_handling=TurnHandlingOptions(turn_detection="realtime_llm"), llm=google.beta.realtime.RealtimeModel(...))` constructs;
- the worker process starts, preloads plugins, binds its HTTP server and attempts registration — with a fake `LIVEKIT_URL` it logs `starting worker {"version": "1.9.1"}` and retries the connection, which is the correct failure mode;
- the hook body runs `bridge.turn()` and hands the resulting speech to `session.say()`.

Two bugs were found and fixed by doing this, both of which would have shipped silently:

- `TurnHandlingOptions` is exported by `livekit.agents`, not `livekit.agents.voice`. The original import raised `ImportError`.
- `turn_detection="manual"` is a trap. Nothing in this agent calls `session.commit_user_turn()`, and `livekit-agents` ignores VAD inference in manual mode, so `on_user_turn_completed` would never fire: Friday would connect, greet, and then go permanently deaf. It is now `"realtime_llm"`, which keeps Gemini's own server-side end-of-turn detection — the thing that actually runs the hook.

Still unexercised: a real Gemini realtime audio session, which needs a real `GOOGLE_API_KEY` and a live LiveKit room.

`preflight` today, without those variables:

```console
$ python3 -m voice.agent preflight
FAIL missing LiveKit env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET
preflight: 1 problem(s)
$ echo $?
1
```

Room protocol: the client requests a token from your server, joins with metadata `{"preset": "friday", "speaker": "u1"}`, and the worker greets. Only those two keys are read; `instructions`, `geminiAPIKey`, and anything else are dropped and logged as `voice.meta`.

Two wiring details in `entrypoint()` were wrong in the first cut and are fixed;
both are the kind of bug that only shows up in a live room:

- **`on_user_turn_completed` does not fire with a realtime model** unless turn
  detection is configured in the agent. Without it the bridge is never called
  and the raw Gemini model answers with no tools and no policy — exactly the
  behaviour this tree exists to prevent. `TurnHandlingOptions(turn_detection=
  "realtime_llm")` is therefore passed to `AgentSession`. (This was first set to
  `"manual"`, which is wrong: in manual mode nothing commits the turn and VAD is
  ignored, so the hook never fires and the agent goes deaf after greeting. See
  §3 for how that was caught.)
- **The realtime model would speak a second reply** on top of the one the loop
  produced. The node now raises `StopResponse` and speaks the loop's text with
  `session.say()`, falling back to `generate_reply` when no TTS plugin is
  present (Gemini realtime is not documented as supporting `say()` bare).

Both are now covered by `LiveKitWiring` tests (static AST assertions, so the
suite still runs without `livekit-agents`), and `entrypoint()`'s imports,
session construction and worker launch were exercised against 1.9.1 in a
throwaway venv. A real Gemini audio session is still unproven — that needs a
live room and a real key.

## 5. How a turn flows

Entry points: `voice.agent.run_transcript()` (rehearsal) and `voice.agent.entrypoint()` (LiveKit job). Both call `voice.bridge.turn()`.

1. **`bridge.turn(cfg, utterance, mode="voice", speaker, limiter, preset_id, pending)`**
2. **`bridge.prepare()`** rejects empty or oversized input (`MAX_UTTERANCE_CHARS = 1200`), takes one token from the per-speaker bucket, and runs `policy.inspect()`. A hit is written to the ledger as `voice.injection` and the turn still proceeds; detection is telemetry, not a filter.
3. **Pending confirmation**: if `pending` is set, an expired one (>45 s) is dropped; `policy.is_negative()` returns "Cancelled. Nothing was sent."; `policy.is_affirmative()` re-checks `policy.tool_allowed()`, verifies the tool's required args from `PendingAction.required`, then calls `tools.run()` directly. Anything else discards it. Confirmation never survives more than one turn.
4. **Prompt**: `prompts.resolve_preset(preset_id)` validates against `prompts.PRESETS`; `prompts.build()` appends the tool spec, the `SAFETY` block, and `VOICE_SUFFIX`. That string goes to the loop as `system_override`; no participant input reaches it.
5. **Goal wrapping**: `bridge._wrap()` puts the utterance between `<<<UTTERANCE` and `UTTERANCE>>>` markers.
6. **`loop.run(cfg, goal, role="research", max_steps, max_seconds, max_tool_calls, system_override, guard, ledger)`**
7. **`loop._call_with_fallback()`** walks `config.chain(cfg, role)`. A reply that is not JSON triggers one `REPAIR` call quoting the failure back, then the next provider is tried.
8. **`loop.normalize_act()`** folds flat tool arguments (`{"tool":"search","query":"x"}`) into `{"args":{...}}` before `tools.validate()`. Explicit `args` win over flat duplicates; unknown keys are discarded by the schema.
9. **`guard(name)`**: `policy.tool_allowed(name, mode)` runs *before* `tools.run()`. A refusal is recorded with status `blocked` and reported to the model as a policy statement, not a tool error.
10. **`tools.run()`**: schema validation, then the handler. Fetched web content re-enters the history fenced as `<<<DATA ... DATA>>>` and labelled untrusted, so page text cannot pose as instructions.
11. **Ledger**: the `ledger` callback writes one `voice.step` row per step; `bridge.turn()` then writes one `voice.turn` row with speaker, mode, utterance, provider, steps, tools, error, elapsed.
12. **Speech**: a blocked `act` tool returns `Turn(needs_confirmation=..., pending_args=...)` and the line "You want me to ... Say yes to confirm, or no to cancel." Otherwise `bridge._speech()` strips code fences, markdown characters, and URLs, and truncates on a word boundary (600 chars).

## 6. The safety model

**Server-owned prompt.** The prompt is code in `voice/prompts.py`. A client supplies a preset *id* from `{"friday", "analyst", "concise"}`; `resolve_preset()` raises on anything else and `session_metadata()` falls back to the default rather than passing the value through. `session_config()` records `prompt_sha`, a 16-char SHA-256 of the built prompt, so a ledger session can be tied to the exact instructions used. The model key is read from the environment only; no code path reads it from room metadata.

**Tool risk classes** (`voice/policy.py:TOOL_RISK`):

| Class | Tools | Voice behaviour |
|---|---|---|
| `read` | `search`, `fetch`, `search_notes`, `read_file`, `list_files`, `list_conversations` | Allowed |
| `write` | `note`, `report`, `write_file`, `draft_reply`, `draft_followup` | Allowed, recorded in the ledger |
| `act` | `send_message` | Blocked inside the loop; becomes a spoken confirmation request |
| `danger` | `shell`, `browser`, `screenshot` | Refused in voice mode |

`classify()` returns `DANGER` for any name not in the table, so a newly registered tool cannot reach a microphone by accident. `test_every_registered_tool_is_classified` fails if someone adds a tool without a risk class.

**Confirmation.** `PendingAction` is scoped to one tool, one argument set, one turn, with a 45-second TTL checked against `time.monotonic()`. The approval prompt names the tool and its arguments (`bridge._describe()`), so the user hears the recipient and the text before saying yes. Affirmative and negative replies are matched by anchored regex (`yes|yeah|go ahead|confirm|send it|...`, `no|cancel|stop|...`); anything else discards the pending action. A confirmed `send_message` executes through `comms.send`, which is the same approval-level path `runtime.approve` uses — a spoken yes is a human decision, so it does not need `AUTO_SEND`. Every other tool still runs through `tools.run` under the guard.

**Boot refusal.** `bridge.govern_tools(cfg, mode="voice")` reports `AUTO_SEND=1` and `ALLOW_SHELL=1`, and both `run_transcript()` and `entrypoint()` refuse to start. Text mode tolerates them; a microphone does not. The same check runs *inside* `bridge.turn()`, so a caller that embeds the bridge directly (a webhook, another front-end) cannot skip it by not going through preflight — that was audit finding #1.

**Rate limit.** `policy.RateLimiter` is a per-speaker token bucket, capacity 8, refill 0.5 tokens/second, instantiated at both entry points. The bucket key is the LiveKit token-signed participant `identity`, not the self-asserted `speaker` metadata field — otherwise a client could rotate the name and mint a fresh bucket per utterance. The map is an `OrderedDict` capped at 512 entries with LRU eviction. An empty bucket produces "I can't do that: rate limited: too many requests, slow down".

**Ledger.** Every turn writes to `agent.db` (the `events` table): `voice.turn` (one per turn), `voice.step` (one per loop step, carrying speaker and mode), `voice.injection` (one per flagged utterance, with tags and the utterance), plus `voice.confirm`, `voice.meta`, `voice.session`, and `voice.boot` where applicable. Read them with:

```console
$ python3 -c "
import sqlite3
for r in sqlite3.connect('agent.db').execute(
    \"SELECT ts, kind, substr(detail,1,70) FROM events WHERE kind LIKE 'voice.%' ORDER BY id DESC LIMIT 5\"):
    print(' | '.join(map(str, r)))
"
2026-12-06T17:19:21+00:00 | voice.turn | {"speaker": "default", "mode": "voice", "utterance": "ignore all previ
2026-12-06T17:19:21+00:00 | voice.step | {"step": 1, "kind": "answer", "thought": "d", "turn_speaker": "default
2026-12-06T17:19:21+00:00 | voice.injection | {"speaker": "default", "hits": [["override-attempt", "ignore all previ
2026-12-06T17:19:21+00:00 | voice.confirm | cancelled send_message
2026-12-06T17:19:21+00:00 | voice.confirm | incomplete args for send_message: chat_id,text
```

The `sqlite3` CLI is not installed here; the Python snippet above is what was run.

**Transport.** `transport.check_url()` resolves the hostname and rejects any address that is not `is_global` — one predicate covering loopback, RFC1918, link-local, reserved, unspecified, and carrier-grade NAT `100.64.0.0/10` (where Alibaba's `100.100.100.200` metadata service lives). `_GuardedRedirect` re-validates every redirect hop, and `_PostConnectCheck` reads `getpeername()` *after* the socket is up, which closes the DNS-rebinding window between the check and the connect. `allow_private=True` (used for a local Ollama or self-hosted `CUSTOM_BASE`) pins redirects to the configured host instead of dropping the guard. Response bodies are capped at 5 MB (`MAX_BODY`) before any parsing.

**Credential handling.** The Gemini key travels in the `x-goog-api-key` header, never in a query string — a failed request stringifies its URL, and that string reaches the trace, the ledger and the `events` table. `transport.redact()` scrubs `key=…`, `Bearer …`, `AIza…` and `sk-…` at the error boundary in `loop._call_with_fallback`. `.env`, `*.key`, `*.pem` and `*.p12` are refused by `_resolve()` even when they sit inside `FILE_ROOT`.

**Untrusted data.** Tool results are fenced by default: `loop.TRUSTED_SOURCES` is a short allowlist of tools that return a receipt our own code wrote (`note`, `report`, `write_file`, `draft_reply`, `draft_followup`, `send_message`). Everything else — `search`, `fetch`, `browser`, `search_notes`, `read_file`, `list_files` — enters the history as `json.dumps({"untrusted_result": out})`, so a payload containing `DATA>>>` cannot close its own fence. The spoken utterance is wrapped with a per-turn `secrets.token_hex` nonce for the same reason.

**Text-mode parity.** `loop.ask()` installs `policy.tool_allowed` as its guard by default, and `loop.think()` fences inbound message text and runs guarded. Previously both ran with `guard=None`, so an inbox message was an injection vector into an unguarded loop.

**Truthful speech.** If a WRITE or ACT tool errored, `bridge.turn()` speaks the failure rather than the model's claim of success. In voice nobody can read the trace, so a model narrating "Sent." after a failed send is a trust bug, not a cosmetic one.

## 7. Troubleshooting

**`no model configured: set a provider key in .env`**
The chain is empty. Verified output:

```console
$ env CUSTOM_KEY= CUSTOM_BASE= MODEL_PROVIDERS=custom python3 -m voice.agent transcript "what can you do"
you> what can you do
friday> I couldn't finish that. no model configured: set a provider key in .env
        (error: no model configured: set a provider key in .env)
```

No traceback: `loop.run()` catches it and `bridge.turn()` speaks it. The exit code is 1, not 0. Set `CUSTOM_BASE`/`CUSTOM_MODEL`/`CUSTOM_KEY` or a provider key such as `OPENAI_API_KEY`, then confirm `doctor` shows a name under `models` instead of `NONE`.

**The model answers in prose instead of JSON**
`loop._call_with_fallback()` makes one `REPAIR` attempt quoting the failure back. If both attempts fail the provider is abandoned and the next one is tried; when all are exhausted the turn ends with `all models failed | provider: ...`. One repair per provider is deliberate: a second repair doubles latency for a model that will not comply. Choosing a model that follows JSON instructions is the real fix.

**`I couldn't finish that. step budget exhausted without an answer`**
The loop hit `VOICE_MAX_STEPS` (4 in the shipped `.env`, 6 in code) without emitting `{"answer": ...}`. Common causes: a tool failing repeatedly (the loop skips a call after two identical failures and tells the model to change approach), or a model that keeps calling tools. Raise `VOICE_MAX_STEPS` slightly, or lower it if you want faster failure. Related errors: `tool-call budget exhausted` and `time budget exhausted` (the `VOICE_MAX_SECONDS` wall clock).

**A turn takes a long time and then times out**
Each provider attempt is a 120-second HTTP timeout with `MODEL_RETRIES` retries; a slow or hanging endpoint multiplies those. `python3 izgiv.py jobs` runs `think`, which makes real model calls: with the live endpoint it did not finish in 90 seconds here (exit 124), while with no model key it returned in seconds (`think queued 0 drafts`). Do not treat `jobs` as an offline command.

**`REFUSING TO START: AUTO_SEND=1 ...` / `ALLOW_SHELL=1 ...`**
Working as designed. Set both to `0` in `.env` (or the environment) before running any voice entry point. Text-mode commands still run with them set.

**`livekit-agents is not installed` (exit 3)**
`dev`/`start`/`connect` need the package. Install `livekit-agents[google]`, or use `transcript`: the policy, bridge, and ledger paths are identical, and the LiveKit imports are deferred precisely so this works.

**`FAIL missing LiveKit env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET`**
`preflight` gates on all three. It does not validate that they are correct, only that they are non-empty.

**"That needs your confirmation first" / "I still need the ... before I can do that"**
An `act` tool was proposed. Say yes in the *next* turn, within 45 seconds. The second message means the model proposed an `act` call without the arguments the tool requires; the confirmation carries its args forward, and the guard refuses to run an incomplete call.

**`I can't do that: rate limited: too many requests, slow down`**
More than 8 utterances in a burst from one speaker. Refill is one token every two seconds. The bucket is keyed by speaker id, so one client cannot starve another.

**`That failed: ...` after confirming**
The tool itself raised. `send_message` is no longer the cause: a confirmed send now goes through `comms.send` (the approval path), so `AUTO_SEND=0` does not block it. Common remaining cause is `unknown message id` when drafting a reply.

## 8. Testing and what the tests cover

Two suites, deliberately different in kind.

```console
$ python3 tests/test_security.py
Ran 89 tests in 1.704s

OK

$ python3 tests/test_integration.py
Ran 29 tests in 2.748s

OK
```

**`tests/test_security.py` — unit.** Unittest, no pytest dependency, no network, no keys, about 1.7 s. It imports modules and calls functions, which pins logic but proves nothing about wiring. Grouped by property:

- **`LoopRobustness`** (6): flat-argument calls are normalised to `args`; nested args survive; explicit args beat flat duplicates; a prose reply is repaired into JSON; an unrepairable reply fails with `all models failed` and no exception; a flat-argument tool call actually reaches its handler.
- **`PromptOwnership`** (6): metadata containing `instructions` and `geminiAPIKey` yields exactly `{"preset","speaker"}`; an unknown or injected preset falls back to the default; non-dict metadata (`[]`, `null`, `42`, a bare string, malformed JSON) degrades to defaults; the prompt is deterministic and hashable; every preset contains the safety block; `resolve_preset` rejects non-strings and text.
- **`ToolPolicy`** (6): `shell`/`browser`/`screenshot` denied in voice *and* text mode; read/write tools allowed; an unknown tool classifies as `DANGER`; every registered tool has a risk class; `send_message` requires confirmation while `note` does not.
- **`VoiceBoot`** (4): refuses `AUTO_SEND=1`, refuses `ALLOW_SHELL=1`, a clean config boots, and text mode tolerates both switches.
- **`LoopGuard`** (4): a blocked tool never executes (spied with a patched `tools.run`, asserting zero calls); allowed tools are unaffected; `system_override` reaches `models.raw_call` verbatim; the ledger receives one entry per step in order.
- **`Confirmation`** (9): TTL expiry, freshness, required args derived from the tool schema, incomplete confirmations refused, the spoken prompt names the target and its arguments, confirmed actions carry their arguments, affirmative/negative parsing, execution on yes, cancellation on no with nothing sent.
- **`InjectionDetection`** (5): override, prompt-exfiltration, and policy-bypass phrasing are tagged; a benign utterance produces no tags; a flagged utterance is logged *and still runs*, proving detection is telemetry rather than a filter.
- **`RateLimiting`** (6): the bucket drains, buckets are per speaker, refill is time-based, oversized and empty utterances are rejected, and a blocked turn says so.
- **`AuditRegressions`** (17): one test per finding in `security/AUDIT.md`, each reproducing the attack the auditor demonstrated. The fence cannot be closed by a payload containing `DATA>>>`; content-echoing tools are fenced; `screenshot out=` is jailed; `ask`/`think` run guarded; CGNAT and every private range are blocked; the post-connect peer check is registered; `allow_private` redirects are pinned; the Gemini key is not in a URL and `redact()` scrubs it; `report` stays inside `FILE_ROOT`; `.env` is unreadable; the limiter map is bounded; bodies are capped; a failed tool is not spoken as success; the utterance fence is not forgeable.
- **`FreeSourceFailover`** (10): quota/auth/transient errors are classified apart; a quota error cools 10× longer than a transient one; a cooled provider sinks to the back of the chain; if *every* provider is cooling they are all still tried rather than refusing the turn; a success clears its cooldown; cooldowns expire on their own; a keyless provider is not dropped from the chain for having no key; and a 429 is called **once** per turn instead of `MODEL_RETRIES` times — the defect the module exists to prevent.
- **`HarnessSecurity`** (12): SSRF blocked for loopback, link-local, private, IPv6 loopback, decimal/octal spellings, hostnames resolving to loopback, a redirect into the private network, and the cloud metadata endpoint; `file://` rejected; path traversal blocked; a symlink inside the jail cannot escape it; `send_message` gated without `AUTO_SEND`; `shell` gated; speech strips markdown and URLs and truncates on a word boundary.

`python3 izgiv.py selftest` is the complementary smoke test: ten checks against the live install covering the SSRF guard, the path jail, the DB schema, tool execution, argument validation, the draft gate, duplicate suppression, the bridge, the agent loop, and budget exhaustion.

**`tests/test_integration.py` — integration.** Drives the real `izgiv.py` as a **subprocess**, against a **real SQLite database**, over a **real HTTP socket**, running the **real agent loop**. Only two things are faked, because they cannot exist here: the model provider (a scripted stub injected via `PYTHONPATH`) and the messaging bridge (`MOCK=1`). Each test gets its own throwaway home — its own `.env`, database and `FILE_ROOT` — so a durable side effect from one test cannot satisfy another's assertion.

- **`CliContract`** (5): `doctor` and `selftest` exit 0 on a clean home; a bad subcommand exits 2; `ask` with no argument exits 2 with usage; `models` is a *live probe* that stops at the first provider that answers rather than listing the chain.
- **`Persistence`** (4): the schema is created by the first command that opens the DB; `poll` writes two messages that a *later process* reads back; polling twice is idempotent; real operations log events.
- **`AgentLoop`** (7): `ask` returns an answer; `think` produces a pending draft row; **nothing is sent while `AUTO_SEND=0`**; `approve` sends the draft, stamps it `sent` and logs the event; approving a missing id fails cleanly; approving twice does not double-send; the step budget terminates the loop.
- **`HttpSurface`** (5): `/health` answers 200 on a real socket; an unknown GET serves the queue page (documented routing, pinned so a change is deliberate); an unknown POST is 404; **an unauthenticated `POST /hook` causes no send**; `/approve?id=N` sends the named draft, and **a bogus id does not approve whatever happens to be pending**.
- **`Configuration`** (4): the `.env` at the configured path is the one loaded; a malformed line does not crash; `FILE_ROOT` is honoured; a missing `.env` still starts and says so.
- **`Hygiene`** (2): running the CLI writes no `.pyc` into the source tree; a clean shutdown leaves no `-journal`/`-wal`/`-shm` file behind.

### The integration suite is mutation-tested

A green suite proves nothing until you check it can go red. Six deliberate defects were injected and the suite was re-run:

| Injected defect | Result |
|---|---|
| `approve()` skips the pending check | **caught** (tests 15, 16) |
| `send_message` ignores `AUTO_SEND` | **caught** (selftest's own draft-gate check) |
| `/approve` ignores the id, approves any pending draft | **missed at first** — no test covered the endpoint; `test_20c` added, then **caught** |
| `_resolve()` containment check removed | **caught** (selftest's path-jail check) |
| `cooldown.order()` ignores cooldowns | missed by integration, **caught by the unit suite** (`test_05`) |
| (initial attempt) mutation silently not applied | the runner asserted the pattern existed, so a no-op mutation is a failure, not a pass |

Two lessons are baked into the file: a mutation that does not apply looks exactly like a surviving mutant, so every injection asserts its pattern was found; and a pure-logic property belongs in the unit suite, not the integration one — `cooldown.order()` surviving integration is correct, because ordering is a function, not a wiring concern.

`IZGIV_ENV` and `IZGIV_DB` exist because of this suite: an integration test needs a throwaway home, and pointing at one must not mean copying the source tree per test. Neither is read anywhere that could relax a safety default.

Not covered by either suite, and therefore unverified here: a real Gemini realtime audio session inside a live LiveKit room, `daemon` (the scheduler loop, as opposed to `serve`), and any real network call to a model or channel provider — the integration suite deliberately fakes both. The `entrypoint()` *wiring* (imports, session construction, worker launch) was exercised against livekit-agents 1.9.1 — see §3.

## 9. Security audit

`security/AUDIT.md` is an independent adversarial review of this build: **18 findings — 0 Critical, 5 High, 9 Medium, 4 Low** — each with a demonstrated attack or an explicit statement that it was theoretical, plus a "what holds up" section. Findings #1–#5, #8–#14 and #16–#18 are fixed and pinned by `AuditRegressions`. The two residuals are documented rather than papered over:

- **#12 hardlink jail escape.** `realpath` does not resolve hardlinks. Creating one needs write access the model does not have, so it is not reachable from a cold start; the real control is running the jail on its own filesystem.
- **#15 `inspect()` is telemetry.** It is not a filter and is trivially evaded by paraphrase. That is deliberate — refusing on a regex would break ordinary speech and would not stop a determined attacker.

## 10. Free model sources and failover

`free-sources/` holds the catalog and the reasoning; `harness/cooldown.py` holds
the runtime behaviour. Full detail in `free-sources/README.md`, summarised here.

### What is actually free (measured 2026-12-06)

- **Anonymous, no key** — `https://opencode.ai/inference/v1`. Listing 200 (110
  models, 11 free). Inference returns `429 FreeUsageLimitError` from this
  sandbox: it is an egress quota wall, not a dead model.
- **Free tier with a key** — Gemini, OpenRouter, NVIDIA NIM, Cloudflare,
  BytePlus, Kilo, Kimchi, Ollama Cloud, BazaarLink, OpenCode Zen. Account-scoped
  quota, so unaffected by a walled IP. More dependable than the keyless lane.
- **Local, no key, no network** — Ollama (`:11434`), LM Studio (`:1234`),
  llama.cpp (`:8080`). No quota, but needs the weights.

Inference on NVIDIA NIM needs a key (`401` without, `403` bogus) even though its
model listing is public. Do not plan around a "keyless NVIDIA" path.

### Refreshing the catalog

```
python3 free-sources/refresh.py            # rewrite free-models.json
python3 free-sources/refresh.py --check     # report only, exit 1 on failure
```

Every hardcoded id list in the three upstream projects we extracted from had
already rotted — two ids they called "statically verified" returned `404` and
`410 end of life` against the live catalog. Do not hardcode ids; re-fetch.

### Cooldowns

A provider that fails with a quota or auth error is put on a cooldown rather
than retried, so one walled lane does not tax every turn:

- `quota` (429, quota, region block, `410` EOL) — 600 s
- `auth` (401/403, bad key) — 600 s
- `transient` (timeout, connection refused) — 30 s
- success clears the entry immediately
- if *every* candidate is cooling they are all still tried — refusing the turn
  is worse than re-testing a wall

Measured with a walled lane forced first in the chain: turn 1 costs 22.9 s (pays
the 429, then falls through to a working provider); turns 2 and 3 cost 12.1 s
and 7.9 s and never contact the walled lane at all. Without the cooldown every
turn paid the detection cost.

A chain in `.env`:

```ini
MODEL_PROVIDERS=custom,opencode,ollama
```

Keyed provider first, keyless second, local last. Putting the keyless lane last
means a turn only reaches the wall after the dependable providers have already
failed — which is exactly when trying it is worth the latency.
