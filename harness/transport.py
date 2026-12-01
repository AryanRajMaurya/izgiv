"""HTTP transport: retries, timeouts, JSON, SSRF guard."""
import ipaddress
import json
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


def check_url(url, allow_private=False):
    """Reject non-http(s) and, unless explicitly allowed, private/local targets."""
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise ValueError("only http(s) URLs are allowed")
    host = (u.hostname or "").strip().lower()
    if not host:
        raise ValueError("missing host")
    if not allow_private:
        if host in ("localhost", "::1") or host.endswith((".local", ".internal")):
            raise ValueError("local host blocked: %s" % host)
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            ip = None
        if ip and (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast):
            raise ValueError("private address blocked: %s" % host)
    return url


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
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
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
