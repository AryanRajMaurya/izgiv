"""Friday bridge: turn a spoken utterance into an izgiv agent run.

This is the seam between the two codebases.

  Friday 2.0 (voice)            this module                izgiv (agent runtime)
  ------------------------      -------------------        ---------------------
  mic -> transcript  ---------> govern -> policy  -------> loop.run(goal)
  speaker <- text    <--------- speech_text  <------------- Result.answer

Design constraints, all learned from reading the Friday 2.0 tree:

1. Friday's agent trusted participant metadata for the system prompt and for
   the Gemini key. Here the preset id is validated against voice/prompts.py and
   the model key comes from the environment only.
2. Voice turns are short and latency-sensitive, so budgets are tighter than the
   text defaults and a turn may not consume the whole tool budget.
3. A voice session has no human reading a trace, so every tool call is written
   to the store's event log with the utterance that caused it.
"""
import json
import os
import re
import secrets

from harness import comms
from harness import config as hconfig
from harness import loop, store, tools
from voice import policy, prompts
from voice.policy import ACT, WRITE

MAX_UTTERANCE_CHARS = 1200
DEFAULT_VOICE_STEPS = 6
DEFAULT_VOICE_TOOL_CALLS = 6
DEFAULT_VOICE_SECONDS = 75


class Turn:
    """Result of one spoken turn."""

    def __init__(self, speech, trace=None, error=None, needs_confirmation=None,
                 blocked=None, provider=None, elapsed=0.0, pending_args=None):
        self.speech = speech
        self.trace = trace or []
        self.error = error
        self.needs_confirmation = needs_confirmation
        self.pending_args = pending_args or {}
        self.blocked = blocked
        self.provider = provider
        self.elapsed = elapsed

    def as_dict(self):
        return {"speech": self.speech, "error": self.error, "provider": self.provider,
                "elapsed_s": round(self.elapsed, 2), "blocked": self.blocked,
                "needs_confirmation": self.needs_confirmation,
                "steps": [{"step": t.get("step"), "tool": t.get("tool"),
                           "status": t.get("status")} for t in self.trace]}


def _describe(tool, args):
    """Speakable summary of a pending action, so a human knows what they approve.

    Approving a bare "shall I?" is not consent: if the arguments came from
    injected page content the user must be able to hear the recipient and the
    text before saying yes.
    """
    if not isinstance(args, dict):
        return tool
    bits = []
    for k in ("chat_id", "to", "recipient", "url", "path"):
        if args.get(k):
            bits.append("%s %s" % (k.replace("_", " "), str(args[k])[:60]))
    for k in ("text", "body", "content", "message"):
        if args.get(k):
            bits.append('saying "%s"' % str(args[k])[:120])
    return "%s (%s)" % (tool, ", ".join(bits)) if bits else tool


def _speech(text, limit=600):
    """Strip what a TTS engine reads badly."""
    t = (text or "").strip()
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"[*_`#>]+", "", t)
    t = re.sub(r"https?://\S+", "a link", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > limit:
        cut = t[:limit]
        t = cut.rsplit(" ", 1)[0] + "."
    return t


def session_config(cfg, preset_id=prompts.DEFAULT_PRESET, role="research"):
    """Server-side session config. Nothing here comes from a participant."""
    preset = prompts.resolve_preset(preset_id)
    return {
        "preset": preset,
        "prompt": prompts.build(preset, voice=True, tools_spec=tools.spec()),
        "prompt_sha": prompts.fingerprint(prompts.build(preset, voice=True)),
        "role": role,
        "model": (hconfig.chain(cfg, role) or [{}])[0].get("name", "none"),
    }


def prepare(cfg, utterance, mode="voice", limiter=None, speaker="default"):
    """Validate and budget a turn before any model call. Returns (ok, reason)."""
    if not utterance or not utterance.strip():
        return False, "empty utterance"
    if len(utterance) > MAX_UTTERANCE_CHARS:
        return False, "utterance too long (%d > %d chars)" % (len(utterance), MAX_UTTERANCE_CHARS)
    if limiter is not None and not limiter.take(speaker):
        return False, "rate limited: too many requests, slow down"
    hits = policy.inspect(utterance)
    if hits:
        store.log("voice.injection", json.dumps({"speaker": speaker, "hits": hits,
                                                "utterance": utterance[:300]}))
    return True, ""


def govern_tools(cfg, mode="voice"):
    """Refuse to start if the configured danger switches are open in voice mode.

    izgiv deliberately allows AUTO_SEND=1 and ALLOW_SHELL=1 for headless text
    deployments. A microphone changes the threat model, so a voice deployment
    refuses to boot with either of them on rather than trusting the prompt to
    hold the line.
    """
    problems = []
    if mode == "voice":
        if cfg.get("AUTO_SEND") == "1":
            problems.append("AUTO_SEND=1 lets the agent send without approval; "
                            "voice mode requires AUTO_SEND=0")
        if cfg.get("ALLOW_SHELL") == "1":
            problems.append("ALLOW_SHELL=1 exposes a shell to a microphone; "
                            "voice mode requires ALLOW_SHELL=0")
    return problems


def turn(cfg, utterance, mode="voice", speaker="default", limiter=None,
         preset_id=prompts.DEFAULT_PRESET, pending=None):
    """Run one utterance through izgiv and return speakable text.

    `pending` is a PendingAction from a previous turn. If the utterance is an
    affirmative and the action has not expired, it is executed; anything else
    discards it. Confirmation never survives more than one turn.

    A confirmed `send_message` goes through `comms.send` rather than the tool:
    the tool refuses under AUTO_SEND=0, which voice mode mandates, but a spoken
    yes is the same human approval that `runtime.approve` acts on, so it takes
    the same path. Every other tool is executed normally.
    """
    ok, why = prepare(cfg, utterance, mode=mode, limiter=limiter, speaker=speaker)
    if not ok:
        return Turn("I can't do that: " + why, blocked=why)

    # Enforce the boot guard at the seam, not only at the process edge. A caller
    # that embeds bridge.turn directly (a webhook, a test, another front-end)
    # never passes through preflight/entrypoint, and with AUTO_SEND=1 an
    # injected page could send a message in the same turn it was summarised.
    problems = govern_tools(cfg, mode=mode)
    if problems:
        store.log("voice.refuse", "; ".join(problems)[:400])
        return Turn("I'm not configured safely, so I won't run. " +
                    "; ".join(problems)[:200], blocked="; ".join(problems))

    # finish a pending confirmation first
    if pending is not None:
        if pending.expired():
            store.log("voice.confirm", "expired %s" % pending.tool)
            pending = None
        elif policy.is_negative(utterance):
            store.log("voice.confirm", "cancelled %s" % pending.tool)
            return Turn("Cancelled. Nothing was sent.")
        elif policy.is_affirmative(utterance):
            allowed, reason = policy.tool_allowed(pending.tool, mode=mode)
            if not allowed:
                return Turn("I'm not allowed to do that.", blocked=reason)
            missing = [k for k in pending.required if not pending.args.get(k)]
            if missing:
                store.log("voice.confirm", "incomplete args for %s: %s"
                          % (pending.tool, ",".join(missing)))
                return Turn("I still need the %s before I can do that."
                            % " and ".join(missing))
            try:
                if pending.tool == "send_message":
                    # approval-level path: the human just said yes out loud
                    out = comms.send(cfg, pending.args.get("chat_id", ""),
                                     pending.args.get("text", ""))
                    store.log("voice.send", json.dumps({
                        "chat_id": pending.args.get("chat_id"),
                        "chars": len(pending.args.get("text") or "")}))
                    out = "message sent" if out is None else str(out)
                else:
                    out = tools.run(pending.tool, pending.args, cfg)
            except Exception as e:
                store.log("voice.confirm", "failed %s: %s" % (pending.tool, e))
                return Turn("That failed: " + _speech(str(e), 200))
            store.log("voice.confirm", "executed %s" % pending.tool)
            return Turn(_speech("Done. " + str(out)))
        else:
            store.log("voice.confirm", "superseded %s" % pending.tool)

    steps = int(cfg.get("VOICE_MAX_STEPS", DEFAULT_VOICE_STEPS))
    tool_calls = int(cfg.get("VOICE_MAX_TOOL_CALLS", DEFAULT_VOICE_TOOL_CALLS))
    seconds = float(cfg.get("VOICE_MAX_SECONDS", DEFAULT_VOICE_SECONDS))

    prompt = prompts.build(prompts.resolve_preset(preset_id), voice=True,
                           tools_spec=tools.spec())
    goal = _wrap(utterance, mode)
    confirm_prefix = "NEEDS_CONFIRMATION:"

    def guard(name):
        """Deny `act` tools here so the loop records them for confirmation.

        Letting an act tool through to the registry does not work: send_message
        itself raises "outbound disabled" under AUTO_SEND=0, the loop treats
        that as a retryable tool error and burns the step budget, and the user
        is never asked. Blocking at the guard is what turns a proposed send into
        a spoken question.
        """
        allowed, reason = policy.tool_allowed(name, mode=mode)
        if allowed and policy.needs_confirmation(name):
            return False, "%s %s must be confirmed out loud before it runs" % (
                confirm_prefix, name)
        return allowed, reason

    def ledger(event):
        event = dict(event)
        event["turn_speaker"] = speaker
        event["turn_mode"] = mode
        store.log("voice.step", json.dumps(event)[:1800])

    res = loop.run(cfg, goal, role="research", max_steps=steps,
                   max_seconds=seconds, max_tool_calls=tool_calls,
                   system_override=prompt, guard=guard, ledger=ledger)

    store.log("voice.turn", json.dumps({
        "speaker": speaker, "mode": mode, "utterance": utterance[:300],
        "provider": res.provider, "steps": res.steps, "tools": res.tool_calls,
        "error": res.error, "elapsed": round(res.elapsed, 2),
    }))

    # an act-class tool may have been blocked inside the loop; surface it with
    # the arguments the model actually proposed, so confirmation is informed
    for t in res.trace:
        if t.get("status") == "blocked":
            args = t.get("args") or {}
            return Turn("You want me to %s. Say yes to confirm, or no to cancel."
                        % _describe(t.get("tool"), args),
                        trace=res.trace, needs_confirmation=t.get("tool"),
                        provider=res.provider, elapsed=res.elapsed, pending_args=args)
    # if the model never produced a final answer, a staged confirmation is why
    staged = [t for t in res.trace
              if confirm_prefix in str(t.get("result", ""))]
    if staged and not res.answer:
        last = staged[-1]
        args = last.get("args") or {}
        return Turn("You want me to %s. Say yes to confirm, or no to cancel."
                    % _describe(last.get("tool"), args),
                    trace=res.trace, needs_confirmation=last.get("tool"),
                    provider=res.provider, elapsed=res.elapsed, pending_args=args)

    if res.error and not res.answer:
        return Turn("I couldn't finish that. " + _speech(res.error, 160),
                    trace=res.trace, error=res.error, provider=res.provider,
                    elapsed=res.elapsed)

    # A model that narrates success is not evidence of success. In voice the
    # user cannot read the trace, so if an ACT or WRITE tool errored, speak the
    # failure rather than the model's claim that it worked.
    failed = [t for t in res.trace
              if t.get("status") == "error"
              and policy.classify(t.get("tool") or "") in (WRITE, ACT)]
    if failed:
        last = failed[-1]
        return Turn("That didn't work: %s failed. %s"
                    % (last.get("tool"), _speech(str(last.get("result") or ""), 140)),
                    trace=res.trace, error="tool failed: %s" % last.get("tool"),
                    provider=res.provider, elapsed=res.elapsed)

    return Turn(_speech(res.answer), trace=res.trace, provider=res.provider,
                elapsed=res.elapsed)


def _wrap(utterance, mode, nonce=None):
    """Wrap the utterance in a marker the speaker cannot forge.

    A fixed "<<<UTTERANCE ... UTTERANCE>>>" fence can be closed by simply saying
    "UTTERANCE>>>" out loud; everything after it then reads as trusted
    instruction. The nonce is generated per turn and never shown to the model as
    a constant, so the boundary cannot be reproduced by the input.
    """
    nonce = nonce or secrets.token_hex(4)
    return ("The user is speaking aloud. Their utterance is between the markers.\n"
            "<<<UTTERANCE-%s\n%s\nUTTERANCE-%s>>>\n"
            "Answer for speech. Remember the hard rules: no shell, no browser, "
            "no sending without confirmation." % (nonce, utterance.strip(), nonce))
