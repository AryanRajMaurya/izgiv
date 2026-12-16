"""Tool registry: schema-validated tools the model can call."""
import base64
import json
import os
import re
import subprocess
import tempfile

from . import transport

REGISTRY = {}


def tool(name, desc, params, danger=False, timeout=None):
    """Register a tool. `params` maps arg name -> (type, required, help)."""
    def deco(fn):
        REGISTRY[name] = {"name": name, "desc": desc, "params": params,
                          "fn": fn, "danger": danger, "timeout": timeout}
        return fn
    return deco


def spec():
    """Compact tool list for the system prompt."""
    lines = []
    for t in REGISTRY.values():
        args = ", ".join("%s:%s" % (k, v[0]) + ("" if v[1] else "?") for k, v in t["params"].items())
        lines.append('- "%s" (%s) %s' % (t["name"], args, t["desc"]))
    return "\n".join(lines)


def validate(name, args):
    t = REGISTRY.get(name)
    if not t:
        raise ValueError("unknown tool: %s" % name)
    args = args or {}
    clean = {}
    for k, (typ, required, _help) in t["params"].items():
        if k not in args or args[k] in (None, ""):
            if required:
                raise ValueError("tool %s missing required arg %s" % (name, k))
            continue
        v = args[k]
        if typ == "int":
            clean[k] = int(v)
        elif typ == "bool":
            clean[k] = bool(v) if not isinstance(v, str) else v.lower() in ("1", "true", "yes")
        else:
            clean[k] = str(v)
    return clean


def run(name, args, cfg, max_chars=4000):
    clean = validate(name, args)
    fn = REGISTRY[name]["fn"]
    if REGISTRY[name].get("timeout"):
        return fn(cfg, timeout=REGISTRY[name]["timeout"], **clean)
    out = fn(cfg, **clean)
    out = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
    return out[:max_chars]


# ---------------- web ----------------
@tool("search", "web search; returns titles and URLs", {"query": ("str", True, "search terms")})
def _search(cfg, query):
    import base64
    import html as htmlmod
    q = transport.urllib.parse.quote(query)
    # 1) DuckDuckGo lite (clean HTML) — sometimes rate-limited to a landing page
    try:
        page = transport.request("GET", "https://lite.duckduckgo.com/lite/?q=" + q,
                                 timeout=25, retries=1)
        # Cap before matching: this pattern has a nested quantifier and
        # backtracks badly on adversarial "<a" soup (500 tags -> 0.5 s,
        # 2000 -> 33 s). The SERP host is not attacker-controlled, so this is
        # only a tail-risk guard, but a stalled worker is a self-inflicted DoS.
        page = page[:2_000_000]
        out = []
        for m in re.finditer(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*class=['\"]result-link['\"][^>]*>(.*?)</a>",
                             page, re.S):
            href = htmlmod.unescape(m.group(1))
            parsed = transport.urllib.parse.parse_qs(transport.urllib.parse.urlparse(href).query).get("uddg")
            if parsed:
                href = transport.urllib.parse.unquote(parsed[0])
            title = htmlmod.unescape(re.sub("<[^>]+>", "", m.group(2))).strip()
            if href.startswith("http"):
                out.append({"title": title, "url": href})
        if out:
            return json.dumps(out[:10], ensure_ascii=False)
    except Exception:
        pass

    # 2) Bing, decoding its /ck/a?u=a1<base64> redirect wrappers
    page = transport.request("GET", "https://www.bing.com/search?q=" + q, timeout=25, retries=1)
    out, seen = [], set()
    for m in re.finditer(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        href = htmlmod.unescape(m.group(1))
        title = htmlmod.unescape(re.sub("<[^>]+>", "", m.group(2))).strip()
        if "/ck/a?" in href:
            target = transport.urllib.parse.parse_qs(
                transport.urllib.parse.urlparse(href).query).get("u", [""])[0]
            if target.startswith("a1"):
                target = target[2:]
            try:
                href = base64.urlsafe_b64decode(target + "=" * (-len(target) % 4)).decode()
            except Exception:
                continue
        if href.startswith("http") and href not in seen:
            seen.add(href)
            out.append({"title": title, "url": href})
    return json.dumps(out[:10], ensure_ascii=False)


@tool("fetch", "read a web page as plain text", {"url": ("str", True, "http(s) URL")})
def _fetch(cfg, url):
    import html as htmlmod
    page = transport.request("GET", url, timeout=30, retries=1)
    page = re.sub(r"(?is)<(script|style|noscript|svg|head)[^>]*>.*?</\1>", " ", page)
    text = htmlmod.unescape(re.sub(r"<[^>]+>", " ", page))
    return re.sub(r"\s+", " ", text).strip()


# ---------------- browser ----------------
CHROME_CANDIDATES = [
    "/var/local/agc/cache/ms-playwright/chromium-1255/chrome-linux64/chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
]


def _chrome(cfg):
    if cfg.get("CHROME_BIN"):
        return cfg["CHROME_BIN"]
    for c in CHROME_CANDIDATES:
        if os.path.exists(c):
            return c
    raise RuntimeError("no chromium binary found; set CHROME_BIN")


def _browse(cfg, url, extract_js, timeout):
    """Headless render via --dump-dom, then optional JS text extraction."""
    transport.check_url(url)
    bin_ = _chrome(cfg)
    out = os.path.join(tempfile.mkdtemp(prefix="browse-"), "dom.html")
    cmd = [bin_, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
           "--hide-scrollbars", "--disable-extensions", "--virtual-time-budget=8000",
           "--user-data-dir=" + tempfile.mkdtemp(prefix="chrome-"),
           url, "--dump-dom"]
    try:
        with open(out, "wb") as fh:
            subprocess.run(cmd, stdout=fh, stderr=subprocess.DEVNULL, timeout=timeout)
        dom = open(out, "rb").read().decode("utf-8", "replace")
    finally:
        try:
            import shutil
            shutil.rmtree(os.path.dirname(out), ignore_errors=True)
        except Exception:
            pass
    if not dom.strip():
        raise RuntimeError("browser returned an empty document")
    return dom


@tool("browser", "render a JS-heavy page in headless Chromium and return its rendered text",
      {"url": ("str", True, "http(s) URL"), "wait_ms": ("int", False, "render budget ms")})
def _browser(cfg, url, wait_ms=6000):
    dom = _browse(cfg, url, None, int(wait_ms) / 1000 + int(cfg.get("CHROME_TIMEOUT", 40)))
    dom = re.sub(r"(?is)<(script|style|noscript|svg|head)[^>]*>.*?</\1>", " ", dom)
    text = re.sub(r"<[^>]+>", " ", dom)
    import html as htmlmod
    return re.sub(r"\s+", " ", htmlmod.unescape(text)).strip()


@tool("screenshot", "screenshot a page to a PNG file and return its path",
      {"url": ("str", True, "http(s) URL"), "out": ("str", False, "output .png path")})
def _screenshot(cfg, url, out=""):
    transport.check_url(url)
    # An attacker-supplied `out` was previously passed straight to Chrome, which
    # will happily overwrite any file the process can reach (e.g. ~/.ssh/
    # authorized_keys). Run it through the same jail as every other path.
    dest = _resolve(cfg, out) if out else os.path.join(
        tempfile.mkdtemp(prefix="shot-"), "shot.png")
    cmd = [_chrome(cfg), "--headless=new", "--no-sandbox", "--disable-gpu",
           "--disable-dev-shm-usage", "--hide-scrollbars", "--window-size=1280,900",
           "--virtual-time-budget=8000", "--screenshot=" + dest, url]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   timeout=int(cfg.get("CHROME_TIMEOUT", 40)))
    if not os.path.exists(dest):
        raise RuntimeError("screenshot failed")
    return dest


# ---------------- knowledge ----------------
@tool("note", "save a durable finding to the local knowledge base", {"text": ("str", True, "finding")})
def _note(cfg, text):
    from . import store
    store.add_note(text)
    return "note saved"


@tool("search_notes", "search previously saved notes and reports", {"query": ("str", True, "keywords")})
def _search_notes(cfg, query):
    from . import store
    rows = store.search_notes(query)
    if not rows:
        return "no matching notes"
    return "\n".join("%s  %s" % (ts, txt[:300]) for ts, txt in rows[:15])


@tool("report", "write the final markdown report", {"title": ("str", True, "title"), "text": ("str", True, "body")})
def _report(cfg, title, text):
    from . import store
    return store.add_report(title, text)


# ---------------- files ----------------
def _resolve(cfg, path, create_parents=False):
    """Resolve a tool path and refuse anything outside FILE_ROOT.

    `abspath` alone is not enough: a symlink inside the jail can point anywhere,
    and `abspath` normalises the text without asking the filesystem. Both sides
    are realpath'd so a link created inside FILE_ROOT cannot be used to read
    /etc/passwd or to write outside the workspace.

    Known limit: realpath does not resolve hardlinks, so an in-jail hardlink to
    an outside inode still passes. Creating one needs write access the model
    does not have, but a sync tool or archive could drop one; run the jail on
    its own filesystem if that matters.
    """
    root = os.path.realpath(os.path.abspath(cfg.get("FILE_ROOT", ".")))
    target = os.path.realpath(os.path.abspath(os.path.join(root, path)))
    if not (target == root or target.startswith(root + os.sep)):
        raise ValueError("path escapes FILE_ROOT: %s" % path)
    # Even inside the jail, credential files are not readable. FILE_ROOT used to
    # default to the repo root, where .env lives, and read_file(".env") is READ
    # class — allowed in voice, and its output went into the model prompt.
    base = os.path.basename(target).lower()
    if base == ".env" or base.startswith(".env.") or base.endswith((".key", ".pem", ".p12")):
        raise ValueError("credential file is not readable through tools: %s" % path)
    if create_parents:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    return target


@tool("read_file", "read a text file inside the workspace", {"path": ("str", True, "relative path")})
def _read_file(cfg, path):
    with open(_resolve(cfg, path), "r", errors="replace") as fh:
        return fh.read()[:20000]


@tool("write_file", "write a text file inside the workspace", {"path": ("str", True, "relative path"),
                                                             "content": ("str", True, "file body")})
def _write_file(cfg, path, content):
    p = _resolve(cfg, path)
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w") as fh:
        fh.write(content)
    return "wrote %d bytes to %s" % (len(content), path)


@tool("list_files", "list files under a workspace directory", {"path": ("str", False, "relative dir")})
def _list_files(cfg, path="."):
    p = _resolve(cfg, path)
    if not os.path.isdir(p):
        raise ValueError("not a directory: %s" % path)
    out = []
    for name in sorted(os.listdir(p))[:200]:
        full = os.path.join(p, name)
        out.append(("%s/" % name) if os.path.isdir(full) else "%s (%d B)" % (name, os.path.getsize(full)))
    return "\n".join(out) or "(empty)"


# ---------------- comms ----------------
@tool("draft_reply", "queue a reply to a conversation for human approval",
      {"message_id": ("str", True, "message id from the inbox"), "text": ("str", True, "reply text")})
def _draft_reply(cfg, message_id, text):
    from . import store
    mid = store.known_message(message_id)
    if not mid:
        raise ValueError("unknown message id: %s" % message_id)
    return "draft queued (#%s) for %s" % (store.add_draft(mid, text), mid)


@tool("draft_followup", "schedule a follow-up for a conversation",
      {"message_id": ("str", True, "message id"), "text": ("str", True, "follow-up text"),
       "hours": ("int", False, "delay in hours")})
def _draft_followup(cfg, message_id, text, hours=48):
    from . import store
    mid = store.known_message(message_id)
    if not mid:
        raise ValueError("unknown message id: %s" % message_id)
    return store.add_followup(mid, text, int(hours))


@tool("list_conversations", "list recent conversations from the connected inboxes",
      {"limit": ("int", False, "how many")})
def _list_conversations(cfg, limit=20):
    from . import comms
    return comms.list_conversations(cfg, int(limit))


@tool("send_message", "send an approved message to a conversation", 
      {"chat_id": ("str", True, "chat id"), "text": ("str", True, "message body")},
      danger=True)
def _send_message(cfg, chat_id, text):
    if cfg.get("AUTO_SEND") != "1":
        raise RuntimeError("outbound disabled: an approved draft must be sent via `approve`")
    from . import comms
    return comms.send(cfg, chat_id, text)


@tool("shell", "run a shell command inside the workspace", {"command": ("str", True, "command line")},
      danger=True)
def _shell(cfg, command):
    if cfg.get("ALLOW_SHELL") != "1":
        raise RuntimeError("shell disabled: set ALLOW_SHELL=1 to enable")
    r = subprocess.run(command, shell=True, cwd=os.path.abspath(cfg.get("FILE_ROOT", ".")),
                       capture_output=True, text=True, timeout=120)
    return "$ %s\n%s\n%s" % (command, r.stdout[-4000:], r.stderr[-2000:])


# ---------------- background subagent queue ----------------
@tool("enqueue_task", "push a multi-step job onto the background subagent queue and return immediately",
      {"title": ("str", True, "short task title"), "goal": ("str", True, "full goal for the background agent")})
def _enqueue_task(cfg, title, goal):
    from . import store
    tid = store.enqueue_task(title, goal, source="izgiv")
    store.log("task.queued", "#%s (%s) from agent" % (tid, title[:100]))
    return "task #%s queued in background: %s" % (tid, title)


@tool("list_tasks", "check status and results of background subagent tasks",
      {"status": ("str", False, "optional status filter: queued, running, done, failed")})
def _list_tasks(cfg, status=""):
    from . import store
    rows = store.list_tasks(12, status=status or None)
    if not rows:
        return "no background tasks"
    lines = []
    for r in rows:
        summary = (r.get("result") or r.get("error") or "")[:180].replace("\n", " ")
        lines.append("#%s [%s] %s — %s" % (r["id"], r["status"], r["title"], summary or r["goal"][:80]))
    return "\n".join(lines)


@tool("get_weather", "get current weather summary for a city",
      {"city": ("str", True, "city name (e.g. Bengaluru, London)")})
def _get_weather(cfg, city):
    import urllib.parse
    import urllib.request
    clean = str(city or "").strip()[:80]
    if not clean:
        raise ValueError("city is required")
    if cfg.get("MOCK") == "1":
        return "weather (%s): Partly cloudy +24C (mock)" % clean
    url = "https://wttr.in/%s?format=3" % urllib.parse.quote(clean)
    req = urllib.request.Request(url, headers={"User-Agent": "izgiv-weather/1.0"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return r.read().decode("utf-8", "replace").strip()[:240]
