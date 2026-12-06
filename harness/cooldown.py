"""Provider cooldown: stop re-hitting a provider that just told us no.

Free model lanes are quota- and egress-walled, and the wall is per-provider,
not per-turn. Without a cooldown a 429 on the first model in the chain is
re-probed on every single turn: the turn still succeeds via fallback, but
every request pays the failing round-trip first, and a keyless lane that
gate-closes turns a fast path into a timeout path.

This is deliberately process-local and in-memory. Persisting it would let a
stale file wedge a lane forever after the operator fixed the key, and the
whole point is to forget quickly.

Two lessons borrowed from `JuwanXu/dsh-free-router` and `ADkun/dsh-free-auto`:

- classify before cooling. A `RATE_LIMIT` window and a bad API key need
  different durations: the first clears on its own, the second only when a
  human edits `.env`. A single blanket cooldown gets one of them wrong.
- never cool a provider that is the only one left. If every candidate is
  cooling the chain must still try them rather than fail the turn outright,
  so the last resort ignores the registry (see `order()`).
"""
import re
import time

# Long enough to outlast a quota window, short enough that a transient blip
# does not cost a minute of wall time. These are guesses, deliberately
# symmetric with what the two upstream plugins chose (600s for a quota wall,
# much less for a timeout).
QUOTA_S = 600
AUTH_S = 600
TRANSIENT_S = 30

# Matching is on the *classified* error text (already redacted by the caller).
_QUOTA = re.compile(
    r"freeusagelimit|free usage limit|\b429\b|rate.?limit|quota|"
    r"insufficient|credit|balance|exceeded your current|region|blocked|"
    r"gone|\b410\b|end of life",
    re.I)
_AUTH = re.compile(r"\b401\b|\b403\b|unauthori[sz]ed|forbidden|invalid.?api.?key|"
                   r"no cookie auth|authentication", re.I)
_TRANSIENT = re.compile(r"timeout|timed out|connection|temporar|unavailable|"
                        r"\b50[0234]\b|reset by peer|dns|refused", re.I)

_STATE = {}  # name -> (until_epoch, kind, detail)


def classify(message):
    """Map a failure message onto one of: quota, auth, transient, other."""
    text = message or ""
    if _QUOTA.search(text):
        return "quota"
    if _AUTH.search(text):
        return "auth"
    if _TRANSIENT.search(text):
        return "transient"
    return "other"


def _duration(kind):
    if kind == "quota":
        return QUOTA_S
    if kind == "auth":
        return AUTH_S
    if kind == "transient":
        return TRANSIENT_S
    return TRANSIENT_S


def record_failure(name, message=None, kind=None):
    """Cool `name` after a failed call. Returns (kind, seconds)."""
    kind = kind or classify(message)
    secs = _duration(kind)
    _STATE[name] = (time.time() + secs, kind, (message or "")[:160])
    return kind, secs


def record_success(name):
    """A provider that answered is healthy again; clear any cooldown."""
    _STATE.pop(name, None)


def set_cooldown(name, seconds, kind="manual", detail=""):
    """Cool a provider explicitly (tests, or an operator 'stop using this')."""
    _STATE[name] = (time.time() + float(seconds), kind, detail)


def cooling(name):
    """Is `name` cooling right now? Clears expired entries as a side effect."""
    hit = _STATE.get(name)
    if not hit:
        return False
    if hit[0] <= time.time():
        _STATE.pop(name, None)
        return False
    return True


def remaining(name):
    hit = _STATE.get(name)
    if not hit:
        return 0.0
    return max(0.0, hit[0] - time.time())


def kinds(name):
    hit = _STATE.get(name)
    return hit[1] if hit else ""


def clear():
    _STATE.clear()


def snapshot():
    """All live cooldowns, expired ones dropped."""
    now = time.time()
    out = {}
    for name, (until, kind, detail) in list(_STATE.items()):
        if until <= now:
            _STATE.pop(name, None)
            continue
        out[name] = {"kind": kind, "remaining_s": round(until - now, 1),
                     "detail": detail}
    return out


def order(chain):
    """Split a resolved provider chain into (ready, cooling) preserving order.

    If nothing is ready, the cooling ones are returned as ready: a turn must
    still be attempted rather than refused outright because every candidate
    happened to be in a cooldown window. That is the difference between "this
    provider is walled" and "there is nothing to try".
    """
    ready = [p for p in chain if not cooling(p["name"])]
    if ready:
        return ready, [p for p in chain if cooling(p["name"])]
    return list(chain), []
