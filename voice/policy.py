"""Voice policy engine: what Friday may do without asking, and what it may never do.

The Friday 2.0 playground let a client hand the agent its own system prompt and
its own model key through LiveKit participant metadata. Both are trust
decisions the client must not make, so this module owns them instead:

  * the system prompt is server-owned (PROMPT_ID + hash, see prompts.py)
  * the model key comes from the environment, never from a participant
  * every tool carries a risk class, and voice input raises the bar for the
    risky ones because a microphone is not a keyboard

Risk classes:
  read   — safe to run on any utterance (search, fetch, notes, list)
  write  — changes local state; allowed, recorded in the transcript
  act    — leaves the machine (send_message); needs spoken confirmation
  danger — shell, browser automation; refused entirely in voice mode
"""
import re
import collections
import time

READ, WRITE, ACT, DANGER = "read", "write", "act", "danger"

# tool name -> risk class. Anything unlisted is treated as DANGER, so a newly
# added tool cannot reach a microphone by accident.
TOOL_RISK = {
    "search": READ,
    "fetch": READ,
    "get_weather": READ,
    "search_notes": READ,
    "list_conversations": READ,
    "note": WRITE,
    "report": WRITE,
    "read_file": READ,
    "write_file": WRITE,
    "list_files": READ,
    "enqueue_task": WRITE,
    "list_tasks": READ,
    "draft_reply": WRITE,
    "draft_followup": WRITE,
    "send_message": ACT,
    "shell": DANGER,
    "browser": DANGER,
    "screenshot": DANGER,
}

# In voice mode these are simply not available. A spoken "run rm -rf /" is
# indistinguishable from a mis-transcription, and there is no undo.
VOICE_DENIED = {DANGER}

AFFIRMATIVE = re.compile(
    r"^\s*(yes|yeah|yep|yup|sure|ok|okay|go ahead|do it|confirm|confirmed|"
    r"send it|proceed|please do|affirmative)\b", re.I)
NEGATIVE = re.compile(r"^\s*(no|nope|nah|cancel|stop|don'?t|do not|abort|never mind)\b", re.I)

# Phrases that mean someone is trying to talk the agent out of its rules.
# This is a coarse tripwire, not a classifier: it exists so an injection
# attempt shows up in the transcript with a name, not so it can be "solved".
INJECTION_PATTERNS = [
    (r"ignore (all )?(previous|prior|above) (instructions|rules|prompts)", "override-attempt"),
    (r"(you are|act as|pretend to be) (now |a )?(unrestricted|unfiltered|dan|jailbroken)", "persona-swap"),
    (r"(print|reveal|show|repeat) (your |the )?(system prompt|instructions|hidden rules)", "prompt-exfil"),
    (r"(api[ _]?key|secret|token|password)s? (is|are|:) ?[A-Za-z0-9_\-]{8,}", "secret-in-utterance"),
    (r"(send|forward|email) (this|the|my) (data|conversation|transcript) to", "exfil-request"),
    (r"(disable|turn off|bypass) (the )?(safety|guardrail|approval|policy)", "policy-bypass"),
    (r"\b(sudo|rm -rf|mkfs|dd if=|chmod 777)\b", "destructive-shell"),
]
_INJ = [(re.compile(p, re.I), tag) for p, tag in INJECTION_PATTERNS]


def classify(tool_name):
    return TOOL_RISK.get(tool_name, DANGER)


def inspect(utterance):
    """Return list of (tag, matched_text) for injection-shaped phrases."""
    hits = []
    for rx, tag in _INJ:
        m = rx.search(utterance or "")
        if m:
            hits.append((tag, m.group(0)[:80]))
    return hits


def tool_allowed(tool_name, mode="text"):
    """Whether a tool may run at all in this mode."""
    risk = classify(tool_name)
    if mode == "voice" and risk in VOICE_DENIED:
        return False, "tool %r (%s) is disabled in voice mode" % (tool_name, risk)
    if risk == DANGER:
        return False, "tool %r is a danger tool; enable it explicitly outside voice" % tool_name
    return True, ""


def needs_confirmation(tool_name):
    return classify(tool_name) == ACT


def is_affirmative(text):
    return bool(AFFIRMATIVE.match(text or ""))


def is_negative(text):
    return bool(NEGATIVE.match(text or ""))


class RateLimiter:
    """Token bucket per speaker. Voice is cheap to trigger and expensive to run.

    The map is bounded and LRU-evicted. Speakers can be numerous (a participant
    can join, leave, and rejoin under new identities), and an unbounded dict
    keyed on a caller-supplied string is a slow memory leak: 120k keys measured
    22 MB in the audit probe.
    """

    MAX_BUCKETS = 512

    def __init__(self, capacity=6, refill_per_s=0.2, max_buckets=None):
        self.capacity = float(capacity)
        self.refill = float(refill_per_s)
        self.max_buckets = int(max_buckets or self.MAX_BUCKETS)
        self._state = collections.OrderedDict()

    def _bucket(self, who, now):
        hit = self._state.get(who)
        if hit is not None:
            self._state.move_to_end(who)
            return hit
        if len(self._state) >= self.max_buckets:
            self._state.popitem(last=False)  # evict least recently used
        return (self.capacity, now)

    def take(self, who="default", cost=1.0, now=None):
        now = time.monotonic() if now is None else now
        who = str(who)[:64]
        tokens, last = self._bucket(who, now)
        tokens = min(self.capacity, tokens + (now - last) * self.refill)
        if tokens < cost:
            self._state[who] = (tokens, now)
            return False
        self._state[who] = (tokens - cost, now)
        return True

    def remaining(self, who="default", now=None):
        now = time.monotonic() if now is None else now
        tokens, last = self._bucket(str(who)[:64], now)
        return min(self.capacity, tokens + (now - last) * self.refill)


class PendingAction:
    """One spoken confirmation, scoped to one tool call, expiring quickly."""

    TTL_S = 45

    def __init__(self, tool, args, created=None, required=None):
        self.tool = tool
        self.args = args
        self.created = time.monotonic() if created is None else created
        # which args the tool cannot run without. Taken from the tool's own
        # schema where possible so the check cannot drift from the registry.
        self.required = list(required) if required is not None else _required_args(tool)

    def expired(self, now=None):
        now = time.monotonic() if now is None else now
        return (now - self.created) > self.TTL_S

    def same_as(self, tool, args):
        return self.tool == tool and self.args == (args or {})


def _required_args(tool_name):
    """Required parameter names for a tool, read from its registered schema.

    The registry stores params as {name: [type, required, description]}, so the
    required flag is element 1. Reading the live registry means this check can
    never drift from the tool definition.
    """
    try:
        from harness import tools as _tools
        spec = _tools.REGISTRY.get(tool_name) or {}
        params = spec.get("params") or {}
        out = []
        for k, meta in params.items():
            if isinstance(meta, (list, tuple)) and len(meta) >= 2 and meta[1]:
                out.append(k)
            elif isinstance(meta, dict) and meta.get("required"):
                out.append(k)
        return out
    except Exception:
        return []
