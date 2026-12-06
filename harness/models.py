"""Model clients: Anthropic, Gemini, and any OpenAI-compatible endpoint."""
import json
import urllib.parse

from . import transport


def _openai(p, system, prompt, max_tokens):
    headers = {"Content-Type": "application/json"}
    if p.get("key"):
        headers["Authorization"] = "Bearer " + p["key"]
    body = {"messages": [{"role": "system", "content": system},
                         {"role": "user", "content": prompt}],
            "max_tokens": max_tokens}
    if p.get("model"):
        body["model"] = p["model"]
    d = transport.post_json(p["base"].rstrip("/") + "/chat/completions", body,
                            headers=headers, timeout=120, retries=1, allow_private=True)
    return d["choices"][0]["message"]["content"]


def _anthropic(p, system, prompt, max_tokens):
    headers = {"x-api-key": p.get("key", ""), "anthropic-version": "2023-06-01",
               "Content-Type": "application/json"}
    body = {"model": p["model"], "max_tokens": max_tokens, "system": system,
            "messages": [{"role": "user", "content": prompt}]}
    d = transport.post_json(p["base"].rstrip("/") + "/messages", body,
                            headers=headers, timeout=120, retries=1)
    return "".join(x.get("text", "") for x in d.get("content", []))


def _gemini(p, system, prompt, max_tokens):
    # The key goes in a header, not the query string: any transport failure
    # stringifies the URL, and that string ends up in trace/ledger/the events
    # table. A query parameter therefore writes the secret to disk.
    url = "%s/models/%s:generateContent" % (p["base"].rstrip("/"), p["model"])
    headers = {"x-goog-api-key": p.get("key", "")}
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens}}
    d = transport.post_json(url, body, headers=headers, timeout=120, retries=1)
    return "".join(x.get("text", "") for x in d["candidates"][0]["content"]["parts"])


BACKENDS = {"openai": _openai, "anthropic": _anthropic, "gemini": _gemini}


def raw_call(p, system, prompt, max_tokens=1200):
    kind = p.get("kind", "openai")
    fn = BACKENDS.get(kind)
    if not fn:
        raise RuntimeError("unknown provider kind: %s" % kind)
    return fn(p, system, prompt, max_tokens)


def parse_json(text):
    """Extract the first JSON object from a model reply."""
    t = (text or "").strip()
    if t.startswith("```"):
        parts = t.split("```")
        t = parts[1] if len(parts) > 1 else t
        t = t.strip()
        if t[:4].lower() == "json":
            t = t[4:].strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    depth, start = 0, None
    for i, ch in enumerate(t):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    return json.loads(t[start:i + 1])
                except Exception:
                    start = None
    raise ValueError("no JSON object in model reply: %r" % t[:160])
