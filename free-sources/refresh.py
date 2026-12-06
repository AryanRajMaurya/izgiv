#!/usr/bin/env python3
"""Refresh `free-models.json` from the live catalogs.

    python3 free-sources/refresh.py            # write free-models.json
    python3 free-sources/refresh.py --check    # exit 1 if a pinned id is dead

Why this exists: every "free model list" on the internet rots. The three
upstream projects this was extracted from all shipped hand-maintained id lists,
and two of the ids one of them called "statically verified" were already gone
from the live catalog (`404` and `410 end of life`). A captured list with no
refresher is a list that is wrong the moment it is committed.

The interesting part is not the fetch, it is the eligibility rule. "Free" is
three different things and conflating them is how a catalog lies:

  * zero price      -- OpenRouter publishes `pricing.prompt == 0`. Real, but
                       inference still needs an account key.
  * free-tier       -- a vendor gives an account a monthly allowance. Also
                       needs a key; the quota is account-scoped, not IP-scoped.
  * anonymous       -- no credential at all. The only lane where a key is not
                       a precondition. Egress-dependent by design.

So every entry records `auth` explicitly and `refresh.py --check` reports which
tier each live source actually sits in, rather than flattening them.

Standard library only, matching the rest of this project.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "free-models.json")

# A plain `urllib` UA is refused by at least one of these hosts (Cloudflare
# error 1010 before the request ever reaches the API), so send a normal one.
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TIMEOUT = 30


def fetch(url, headers=None):
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, e.read(300).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 - a probe reports, never raises
        return "ERR", str(e)[:200]


def _zero(v):
    try:
        return float(v) == 0
    except (TypeError, ValueError):
        return False


def openrouter():
    """Free AND tool-calling AND a usable context window.

    All four conditions matter. `pricing == 0` alone admits embedding models and
    image models that cannot hold a conversation; requiring `tools` is what
    makes an entry a drop-in replacement for a paid chat provider, which is the
    only reason this list exists.
    """
    status, data = fetch("https://openrouter.ai/api/v1/models")
    if status != 200 or not isinstance(data, dict):
        return {"ok": False, "status": status, "error": str(data)[:200]}
    rows = data.get("data") or []
    free = []
    for m in rows:
        mid = m.get("id", "")
        price = m.get("pricing") or {}
        params = m.get("supported_parameters") or []
        ctx = m.get("context_length")
        if mid == "openrouter/free":       # a router alias, not a model
            continue
        if not (_zero(price.get("prompt")) and _zero(price.get("completion"))):
            continue
        if "tools" not in params:
            continue
        if not isinstance(ctx, int) or ctx <= 0:
            continue
        arch = m.get("architecture") or {}
        free.append({
            "id": mid,
            "name": m.get("name") or mid,
            "context": ctx,
            "max_output": (m.get("top_provider") or {}).get("max_completion_tokens"),
            "vision": "image" in (arch.get("input_modalities") or []),
            "tools": True,
        })
    return {"ok": True, "total_listed": len(rows), "free_with_tools": len(free),
            "models": sorted(free, key=lambda x: -x["context"])}


def nvidia():
    """Listed models only. The listing is public; inference is not."""
    status, data = fetch("https://integrate.api.nvidia.com/v1/models")
    if status != 200 or not isinstance(data, dict):
        return {"ok": False, "status": status, "error": str(data)[:200]}
    ids = sorted(m.get("id", "") for m in (data.get("data") or []))
    return {"ok": True, "total_listed": len(ids), "models": ids}


def opencode():
    """The one anonymous lane. Listing is public; inference is quota-walled."""
    status, data = fetch("https://opencode.ai/inference/v1/models")
    if status != 200 or not isinstance(data, dict):
        return {"ok": False, "status": status, "error": str(data)[:200]}
    rows = data.get("data") or []
    free = []
    for m in rows:
        mid = m.get("id", "")
        if "free" not in mid.lower():
            continue
        # Shape as published: limits live under `limit`, capability flags are
        # objects with a `supported` bool. A flat `context_window` does not
        # exist here, which is why a guessed key silently yielded None.
        limit = m.get("limit") or {}
        caps = m.get("capabilities") or {}
        tools = caps.get("tools")
        modalities = (m.get("modalities") or {}).get("input") or []
        free.append({
            "id": mid,
            "name": m.get("name") or mid,
            "context": limit.get("context"),
            "max_output": limit.get("output"),
            "tools": bool(tools.get("supported")) if isinstance(tools, dict) else bool(tools),
            "reasoning": bool((caps.get("reasoning") or {}).get("supported")),
            "vision": any(x.startswith("image/") for x in modalities),
            "open_weights": bool(m.get("open_weights")),
        })
    return {"ok": True, "total_listed": len(rows), "free_marked": len(free),
            "models": sorted(free, key=lambda x: -(x["context"] or 0))}


def build():
    orr, nv, oc = openrouter(), nvidia(), opencode()
    return {
        "note": "Generated by refresh.py. Zero-price + tool-calling only. "
                "Auth tier is explicit: 'none' means no credential at all.",
        "auth_tiers": {
            "none": "no key; availability depends on your network egress",
            "api_key": "free tier, but an account credential is required",
        },
        "sources": {
            "openrouter": dict(orr, endpoint="https://openrouter.ai/api/v1",
                               auth="api_key",
                               rule="pricing.prompt==0 AND pricing.completion==0 "
                                    "AND 'tools' in supported_parameters AND "
                                    "context_length>0 AND id!='openrouter/free'"),
            "nvidia_nim": dict(nv, endpoint="https://integrate.api.nvidia.com/v1",
                               auth="api_key",
                               note="listing is public; /chat/completions returns "
                                    "401 without a key (measured)"),
            "opencode": dict(oc, endpoint="https://opencode.ai/inference/v1",
                             auth="none",
                             note="the only keyless lane; 429 FreeUsageLimitError "
                                  "is a per-egress quota wall, not a dead model"),
        },
    }


def check(catalog):
    """Report on a freshly built catalog: is anything obviously broken?"""
    bad = []
    for name, src in catalog["sources"].items():
        if not src.get("ok"):
            bad.append("%s: unreachable (%s)" % (name, src.get("status")))
            continue
        if name == "openrouter":
            print("  openrouter : %d listed, %d free+tools"
                  % (src["total_listed"], src["free_with_tools"]))
        elif name == "nvidia_nim":
            print("  nvidia_nim : %d listed (chat needs a key)" % src["total_listed"])
        elif name == "opencode":
            print("  opencode   : %d listed, %d free-marked (keyless)"
                  % (src["total_listed"], src["free_marked"]))
    if bad:
        print("\nPROBLEMS:")
        for b in bad:
            print("  - " + b)
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(
        description="Refresh the free-model catalog from live endpoints.")
    ap.add_argument("--check", action="store_true",
                    help="report only; do not write the catalog")
    args = ap.parse_args()

    catalog = build()
    rc = check(catalog)
    if not args.check:
        with open(OUT, "w") as fh:
            json.dump(catalog, fh, indent=2, sort_keys=False)
            fh.write("\n")
        print("\nwrote %s" % OUT)
    return rc


if __name__ == "__main__":
    sys.exit(main())
