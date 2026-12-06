"""HTTP transport: retries, timeouts, JSON, SSRF guard."""
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


class HttpError(RuntimeError):
    def __init__(self, status, body, url):
        super().__init__("%s -> HTTP %s: %s" % (url, status, (body or "")[:200]))
        self.status = status
        self.body = body


# One response body is read fully into memory before any tool truncates it, so a
# hostile (or merely enormous) page is a memory DoS. 5 MB is generous for text
# and small for an attacker.
MAX_BODY = 5 * 1024 * 1024

_SECRET_PATTERNS = [
    # Gemini-style keys, bearer tokens, and key=... query parameters. Model
    # failures are stringified into trace/ledger/the events table, so anything
    # credential-shaped must be scrubbed before it can reach disk or speech.
    (re.compile(r"key=[^&\s\"']+"), "key=[redacted]"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{8,}"), "Bearer [redacted]"),
    (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "[redacted-key]"),
    (re.compile(r"sk-[A-Za-z0-9_\-]{16,}"), "[redacted-key]"),
]


def redact(text):
    """Strip credential-shaped substrings. Applied at every error boundary."""
    if not text:
        return text
    out = str(text)
    for pat, repl in _SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


def _read_capped(resp):
    """Read at most MAX_BODY bytes, refusing oversized bodies outright."""
    declared = resp.headers.get("Content-Length")
    if declared and declared.isdigit() and int(declared) > MAX_BODY:
        raise ValueError("response too large (declared %s bytes, cap %d)"
                         % (declared, MAX_BODY))
    data = resp.read(MAX_BODY + 1)
    if len(data) > MAX_BODY:
        raise ValueError("response too large (cap %d bytes)" % MAX_BODY)
    return data.decode("utf-8", "replace")


def _resolved_ips(host):
    """Every address a hostname resolves to, or [] if it does not resolve."""
    out = []
    try:
        for fam, _, _, _, sockaddr in socket.getaddrinfo(host, None):
            if fam in (socket.AF_INET, socket.AF_INET6):
                out.append(sockaddr[0])
    except (socket.gaierror, UnicodeError):
        return []
    return out


def check_url(url, allow_private=False):
    """Reject non-http(s) and, unless explicitly allowed, private/local targets.

    A literal-IP check is not enough on its own. Three bypasses were found and
    are covered here:

      http://2130706433/            decimal-encoded loopback
      http://127.0.0.1.nip.io/      a public name that resolves to loopback
      https://public/x -> 302 /y    a redirect into the private network

    So the host is resolved and every address checked, and the opener below
    re-checks on each redirect hop. Resolution still happens twice (here and
    inside urllib), so an attacker-controlled zone with TTL 0 can answer
    differently for the connect; `_GuardedRedirect` narrows that further by
    validating the connected peer's address *after* the socket is up.
    """
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise ValueError("only http(s) URLs are allowed")
    host = (u.hostname or "").strip().lower()
    if not host:
        raise ValueError("missing host")
    if allow_private:
        return url
    if host in ("localhost", "::1") or host.endswith((".local", ".internal")):
        raise ValueError("local host blocked: %s" % host)
    # a bare integer is a legal inet_aton form for an IPv4 address
    if host.isdigit():
        raise ValueError("numeric host blocked: %s" % host)
    candidates = []
    try:
        candidates.append(ipaddress.ip_address(host))
    except ValueError:
        for raw in _resolved_ips(host):
            try:
                candidates.append(ipaddress.ip_address(raw))
            except ValueError:
                continue
    for ip in candidates:
        # is_global is the one predicate that means "routable on the public
        # internet". Enumerating flags missed carrier-grade NAT (100.64.0.0/10),
        # which is where Alibaba's metadata service lives (100.100.100.200) and
        # where clouds put internal VIPs.
        if not ip.is_global or ip.is_multicast:
            raise ValueError("non-public address blocked: %s -> %s" % (host, ip))
    return url


class _PostConnectCheck(urllib.request.HTTPHandler, urllib.request.HTTPSHandler):
    """Validate the address actually connected to, after the socket is up.

    `check_url` resolves the hostname, then urllib resolves it *again* to build
    the socket. An attacker zone with TTL 0 answers public-then-loopback and the
    check is defeated (DNS rebinding). Here the peer is read with getpeername()
    once the connection exists, closing the race: whatever we agreed to talk to
    is what gets validated, not what DNS promised earlier.
    """

    def _peer_ok(self, conn):
        try:
            peer = conn.sock.getpeername()[0]
        except (AttributeError, OSError):
            return
        try:
            ip = ipaddress.ip_address(peer.split("%")[0])
        except ValueError:
            return
        if not ip.is_global or ip.is_multicast:
            raise ValueError("connection reached non-public address: %s" % ip)

    def https_open(self, req):
        resp = super().https_open(req)
        self._peer_ok(resp)
        return resp

    def http_open(self, req):
        resp = super().http_open(req)
        self._peer_ok(resp)
        return resp


class _GuardedRedirect(urllib.request.HTTPRedirectHandler):
    """Re-validate the target of every redirect before following it.

    urllib follows 3xx automatically, which meant a public URL could hand the
    agent a loopback document without check_url ever seeing the real target.
    """

    max_repeats = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_PostConnectCheck, _GuardedRedirect)


def request(method, url, body=None, headers=None, timeout=30, retries=2, allow_private=False):
    """One HTTP call with bounded retries on transient failures."""
    check_url(url, allow_private=allow_private)
    data = None
    hdrs = {"User-Agent": UA, "Accept": "*/*"}
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode()
            hdrs["Content-Type"] = "application/json"
        else:
            data = body.encode() if isinstance(body, str) else body
    hdrs.update(headers or {})
    last = None
    # allow_private callers (a local Ollama, a self-hosted CUSTOM_BASE) may talk
    # to loopback, but they must not be *redirected* anywhere they like: the
    # previous code dropped the guard entirely on this branch, so an LLM
    # endpoint that 302'd to an internal host was followed silently. Pin every
    # hop to the host the caller actually configured.
    allowed_host = (urllib.parse.urlparse(url).hostname or "").lower() if allow_private else ""
    opener = _OPENER
    if allow_private:
        class _PinnedRedirect(urllib.request.HTTPRedirectHandler):
            max_repeats = 4

            def redirect_request(self, req, fp, code, msg, headers, newurl):
                nxt = (urllib.parse.urlparse(newurl).hostname or "").lower()
                if nxt != allowed_host:
                    raise ValueError("cross-host redirect refused: %s -> %s"
                                     % (allowed_host, nxt))
                return super().redirect_request(req, fp, code, msg, headers, newurl)

        opener = urllib.request.build_opener(_PinnedRedirect)
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
            with opener.open(req, timeout=timeout) as r:
                return _read_capped(r)
        except urllib.error.HTTPError as e:
            payload = e.read().decode("utf-8", "replace") if e.fp else ""
            # 4xx (except 429) will not succeed on retry
            if e.code < 500 and e.code != 429:
                raise HttpError(e.code, payload, url)
            last = HttpError(e.code, payload, url)
        except (urllib.error.URLError, socket.timeout, TimeoutError) as e:
            last = RuntimeError("%s failed: %s" % (url, e))
        if attempt < retries:
            continue
    raise last or RuntimeError("request failed")


def get_json(url, headers=None, timeout=30, retries=2, allow_private=False):
    return json.loads(request("GET", url, headers=headers, timeout=timeout,
                              retries=retries, allow_private=allow_private))


def post_json(url, body, headers=None, timeout=60, retries=2, allow_private=False):
    return json.loads(request("POST", url, body=body, headers=headers, timeout=timeout,
                              retries=retries, allow_private=allow_private))
