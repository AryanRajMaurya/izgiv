"""Friday 2.0 voice worker — LiveKit front-end over the izgiv agent runtime.

Run it the way Friday 2.0's agent is run:

    python -m voice.agent dev      # livekit-agents dev mode
    python -m voice.agent start    # production worker

The difference from Friday 2.0's `agent/main.py` is who owns the trust boundary.
There, the browser pushed `instructions` and `geminiAPIKey` through participant
metadata and the worker used both. Here the worker accepts only a PRESET ID and
a speaker id; the prompt, the model key and the tool policy all come from the
server.

The room protocol (what the Nuxt/React client does):
  1. client requests a token from your server (server/ LiveKit token route)
  2. client joins the room with metadata {"preset": "friday", "speaker": "u1"}
  3. worker connects, reads that metadata, and greets
  4. client publishes audio; LiveKit's turn detector emits the transcript and
     calls `on_user_turn_completed`
  5. worker replies in-chat and, for act-class tools, asks for confirmation

There is deliberately no RPC entry point. An earlier version of this docstring
advertised `friday.utterance`, which never existed — had it been implemented as
described it would have bypassed rate limiting and utterance inspection. Text
input goes through `transcript` (offline) or the ASR path above, both of which
call `bridge.turn` and therefore share the same budget, limiter and policy.

If livekit-agents is not installed, `python -m voice.agent transcript` still
rehearses the whole loop offline with typed utterances, which is how the tests
exercise it. The LiveKit imports are deliberately deferred so the policy and
bridge layers stay testable on a machine with no audio stack.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness import config as hconfig
from harness import store
from voice import bridge, policy, prompts

REQUIRED_ENV = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")


def session_metadata(meta):
    """Parse participant metadata into a whitelisted config.

    Only `preset` and `speaker` are read. `instructions`, `geminiAPIKey` and
    every other key Friday 2.0 used to honour are ignored by construction —
    there is no code path that copies them into the agent.
    """
    if not meta:
        return {"preset": prompts.DEFAULT_PRESET, "speaker": "anonymous"}
    try:
        data = json.loads(meta)
    except Exception:
        store.log("voice.meta", "rejected non-JSON metadata: %r" % str(meta)[:120])
        return {"preset": prompts.DEFAULT_PRESET, "speaker": "anonymous"}
    if not isinstance(data, dict):
        return {"preset": prompts.DEFAULT_PRESET, "speaker": "anonymous"}
    try:
        preset = prompts.resolve_preset(data.get("preset", prompts.DEFAULT_PRESET))
    except ValueError as e:
        store.log("voice.meta", "rejected preset: %s" % e)
        preset = prompts.DEFAULT_PRESET
    speaker = str(data.get("speaker") or "anonymous")[:64]
    ignored = sorted(k for k in data if k not in ("preset", "speaker"))
    if ignored:
        store.log("voice.meta", "ignored client keys: %s" % ", ".join(ignored))
    return {"preset": preset, "speaker": speaker}


def session_voice(meta):
    """Parse whitelisted Gemini Realtime voice from participant metadata."""
    if not meta:
        return prompts.DEFAULT_VOICE
    try:
        data = json.loads(meta) if isinstance(meta, str) else meta
    except Exception:
        return prompts.DEFAULT_VOICE
    if not isinstance(data, dict):
        return prompts.DEFAULT_VOICE
    try:
        return prompts.resolve_voice(data.get("voice", prompts.DEFAULT_VOICE))
    except ValueError:
        return prompts.DEFAULT_VOICE


def preflight(cfg=None):
    """Everything that must be true before a voice worker accepts a room."""
    cfg = cfg or hconfig.load()
    problems = list(bridge.govern_tools(cfg, mode="voice"))
    missing = [k for k in REQUIRED_ENV if not os.environ.get(k)]
    if missing:
        problems.append("missing LiveKit env: " + ", ".join(missing))
    if not hconfig.chain(cfg, "research"):
        problems.append("no model configured: set a provider key in .env")
    return problems


def run_transcript(cfg=None, utterances=None, preset=prompts.DEFAULT_PRESET,
                   speaker="cli", out=sys.stdout):
    """Offline rehearsal: feed utterances, print what Friday would say."""
    cfg = cfg or hconfig.load()
    problems = bridge.govern_tools(cfg, mode="voice")
    if problems:
        for p in problems:
            print("REFUSING TO START:", p, file=out)
        return 2
    limiter = policy.RateLimiter(capacity=8, refill_per_s=0.5)
    pending = None
    failures = 0
    for line in (utterances or []):
        t = bridge.turn(cfg, line, mode="voice", speaker=speaker,
                        limiter=limiter, preset_id=preset, pending=pending)
        pending = None
        if t.needs_confirmation:
            pending = policy.PendingAction(t.needs_confirmation, t.pending_args)
        print("you>", line, file=out)
        print("izgiv>", t.speech, file=out)
        if t.error:
            failures += 1
            print("        (error: %s)" % t.error, file=out)
        print(file=out)
    # a rehearsal that produced no answer must not look like success to a caller
    return 1 if failures else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cfg = hconfig.load()

    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]

    if cmd == "preflight":
        problems = preflight(cfg)
        for p in problems:
            print("FAIL", p)
        print("preflight:", "ok" if not problems else "%d problem(s)" % len(problems))
        return 0 if not problems else 1

    if cmd == "transcript":
        rest = argv[1:]
        if rest and os.path.exists(rest[0]):
            lines = [l.strip() for l in open(rest[0]) if l.strip()]
        elif len(rest) == 1:
            lines = [rest[0]]
        elif rest:
            lines = rest
        else:
            lines = ["what can you do", "search for the livekit agents changelog",
                     "send a message to acme corp saying I am available tuesday"]
        return run_transcript(cfg, lines)

    if cmd in ("dev", "start", "connect"):
        problems = preflight(cfg)
        if problems:
            for p in problems:
                print("REFUSING TO START:", p, file=sys.stderr)
            return 2
        try:
            from livekit.agents import cli, WorkerOptions
        except ImportError:
            print("livekit-agents is not installed. Install it with:\n"
                  "    pip install 'livekit-agents[google]'\n"
                  "or run `python -m voice.agent transcript` to rehearse offline.",
                  file=sys.stderr)
            return 3
        return cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))

    print("unknown command %r (try preflight, transcript, dev, start)" % cmd, file=sys.stderr)
    return 2


async def entrypoint(ctx):  # pragma: no cover - requires livekit runtime
    """LiveKit job entrypoint. One room, one speaker, one policy object.

    Two things here are easy to get wrong and were both wrong in the first cut:

    1. With a realtime model, `on_user_turn_completed` does not fire unless turn
       detection is configured in the agent, so the bridge would never be
       called and Friday would answer from the raw model with no tools and no
       policy. Turn detection is therefore pinned to "realtime_llm": it keeps
       Gemini's own server-side end-of-turn detection, which is what runs the
       hook. "manual" looks like the right answer and is not — nothing calls
       commit_user_turn() and VAD events are ignored in that mode, so the agent
       would greet and then go permanently deaf.

    2. A realtime model would then also generate its own reply, producing two
       answers per turn. Raising StopResponse suppresses that, and
       `session.say()` speaks the text our loop produced.

    VERIFIED against livekit-agents 1.9.1 (2026-12-06): imports resolve,
    AgentSession + RealtimeModel construct, the worker registers and retries
    against a live endpoint, and the hook body runs bridge.turn() and speaks
    its result. What is still unexercised is a real Gemini realtime audio
    session, which needs a real GOOGLE_API_KEY and a live LiveKit room.
    """
    from livekit.agents import llm
    from livekit.agents.llm import ChatContext, ChatMessage, StopResponse
    from livekit.agents.voice import Agent, AgentSession
    # TurnHandlingOptions is exported from livekit.agents, not
    # livekit.agents.voice, and it is a TypedDict taking
    # turn_detection: TurnDetectionMode. Verified against livekit-agents 1.9.1.
    from livekit.agents import TurnHandlingOptions
    from livekit.plugins import google

    cfg = hconfig.load()
    problems = bridge.govern_tools(cfg, mode="voice")
    if problems:
        store.log("voice.boot", "refused: %s" % "; ".join(problems))
        raise RuntimeError("; ".join(problems))

    await ctx.connect()
    participant = await ctx.wait_for_participant()
    conf = session_metadata(participant.metadata)
    # Rate-limit on the token-signed identity, never on self-asserted metadata.
    # `speaker` comes from participant metadata, which the client may rewrite on
    # every turn; keying buckets on it lets a client mint a fresh bucket per
    # utterance and makes the limiter a no-op. Identity is bound into the access
    # token the server issued, so it cannot be rotated mid-session.
    limiter_key = str(getattr(participant, "identity", "") or conf["speaker"])[:96]
    voice_name = session_voice(participant.metadata)
    pconf = bridge.session_config(cfg, preset_id=conf["preset"])
    store.log("voice.session", json.dumps({"speaker": conf["speaker"],
                                           "identity": limiter_key,
                                           "preset": pconf["preset"],
                                           "prompt_sha": pconf["prompt_sha"],
                                           "model": pconf["model"]}))

    limiter = policy.RateLimiter(capacity=8, refill_per_s=0.5)
    state = {"pending": None, "session": None}  # type: dict

    class IzgivVoiceAgent(Agent):
        def __init__(self):
            super().__init__(instructions=pconf["prompt"])

        async def on_user_turn_completed(self, turn_ctx: ChatContext,
                                         new_message: ChatMessage) -> None:
            text = (new_message.text_content or "").strip()
            if not text:
                raise StopResponse()
            res = bridge.turn(cfg, text, mode="voice", speaker=limiter_key,
                              limiter=limiter, preset_id=pconf["preset"],
                              pending=state["pending"])
            state["pending"] = None
            if res.needs_confirmation:
                state["pending"] = policy.PendingAction(res.needs_confirmation,
                                                        res.pending_args)
            # the agent's own model must not answer on top of ours
            session = state["session"]
            try:
                pkt = json.dumps({
                    "type": "turn",
                    "utterance": text,
                    "speech": res.speech,
                    "provider": res.provider,
                    "needs_confirmation": res.needs_confirmation,
                }).encode("utf-8")
                await ctx.room.local_participant.publish_data(pkt, reliable=True, topic="izgiv.turn")
            except Exception:
                pass
            if session is not None and res.speech:
                try:
                    session.say(res.speech)
                except Exception as e:
                    # Gemini realtime is not documented as supporting say()
                    # without a separate TTS plugin. Fall back to asking the
                    # model to speak the exact text, so a missing TTS plugin
                    # degrades instead of going silent.
                    store.log("voice.say", "say() failed, falling back: %s" % str(e)[:200])
                    await session.generate_reply(
                        instructions="Say exactly this and nothing else: " + res.speech)
            raise StopResponse()

    session = AgentSession(
        # NOT "manual". With turn_detection="manual" nothing in this agent calls
        # session.commit_user_turn(), and livekit-agents ignores VAD inference in
        # that mode (agent_activity.on_vad_inference_done returns early), so
        # on_user_turn_completed would never fire and Friday would go deaf after
        # the greeting. "realtime_llm" keeps the Gemini model's own server-side
        # turn detection, which is what emits the end-of-turn that runs our hook.
        turn_handling=TurnHandlingOptions(turn_detection="realtime_llm"),
        llm=google.beta.realtime.RealtimeModel(
            voice=voice_name, temperature=0.8,
            api_key=os.environ.get("GOOGLE_API_KEY") or None,
        ),
    )
    state["session"] = session
    await session.start(
        room=ctx.room,
        agent=IzgivVoiceAgent(),
    )
    await session.generate_reply(
        instructions="Greet the user in one sentence and say you are ready."
    )


if __name__ == "__main__":
    sys.exit(main())
