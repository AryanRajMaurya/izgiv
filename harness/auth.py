"""Dashboard password lock, signed session cookies, and API bearer auth.

Uses Python standard library only (hmac, hashlib, secrets, base64, OrderedDict).
When neither DASHBOARD_PASSWORD nor AUTH_TOKEN is set (local dev & integration
test harness), auth is inactive so existing local workflows keep working. On
public binds / Render (render.yaml generates both secrets), every UI and API
route except /health, /login, and /logout enforces valid session or token auth.
"""
import base64
import collections
import hashlib
import hmac
import http.cookies
import secrets
import time

COOKIE_NAME = "izgiv_sess"
MAX_FAILED_BUCKETS = 512
RATE_MAX_ATTEMPTS = 8
RATE_WINDOW_S = 60


class AuthGuard:
    """Stateless HMAC session tokens + bounded per-IP login rate limiter."""

    def __init__(self, cfg):
        self.password = str(cfg.get("DASHBOARD_PASSWORD") or "")
        self.api_token = str(cfg.get("AUTH_TOKEN") or "")
        raw_secret = str(cfg.get("SESSION_SECRET") or "")
        if not raw_secret:
            raw_secret = hashlib.sha256(
                ("izgiv:" + self.password + ":" + self.api_token + ":" + secrets.token_hex(16)).encode()
            ).hexdigest()
        self.secret = raw_secret.encode("utf-8")
        self.ttl_s = int(cfg.get("SESSION_TTL_S") or 86400 * 7)
        self._failures = collections.OrderedDict()

    @property
    def enabled(self):
        return bool(self.password or self.api_token)

    def _sign(self, payload_b64):
        return hmac.new(self.secret, payload_b64.encode("ascii"), hashlib.sha256).hexdigest()

    def issue_session(self, subject="owner"):
        exp = int(time.time()) + self.ttl_s
        nonce = secrets.token_hex(8)
        raw = f"{subject}|{exp}|{nonce}".encode("utf-8")
        b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        sig = self._sign(b64)
        return f"{b64}.{sig}"

    def verify_session(self, token):
        if not token or "." not in token:
            return False
        b64, sig = token.split(".", 1)
        expected = self._sign(b64)
        if not hmac.compare_digest(sig, expected):
            return False
        try:
            padded = b64 + "=" * (-len(b64) % 4)
            decoded = base64.urlsafe_b64decode(padded).decode("utf-8")
            _subject, exp_s, _nonce = decoded.split("|", 2)
            return int(exp_s) > int(time.time())
        except Exception:
            return False

    def verify_password(self, candidate):
        if not self.password:
            return False
        return hmac.compare_digest(str(candidate or "").encode("utf-8"), self.password.encode("utf-8"))

    def verify_api_token(self, candidate):
        if not self.api_token:
            return False
        return hmac.compare_digest(str(candidate or "").encode("utf-8"), self.api_token.encode("utf-8"))

    def rate_limited(self, ip, now=None):
        now = time.monotonic() if now is None else now
        key = str(ip or "unknown")[:64]
        times = self._failures.get(key) or []
        times = [t for t in times if now - t < RATE_WINDOW_S]
        self._failures[key] = times
        if key in self._failures:
            self._failures.move_to_end(key)
        return len(times) >= RATE_MAX_ATTEMPTS

    def record_failure(self, ip, now=None):
        now = time.monotonic() if now is None else now
        key = str(ip or "unknown")[:64]
        times = [t for t in (self._failures.get(key) or []) if now - t < RATE_WINDOW_S]
        times.append(now)
        if key not in self._failures and len(self._failures) >= MAX_FAILED_BUCKETS:
            self._failures.popitem(last=False)
        self._failures[key] = times

    def clear_failures(self, ip):
        self._failures.pop(str(ip or "unknown")[:64], None)

    def cookie_from_headers(self, headers):
        raw = headers.get("Cookie", "")
        if not raw:
            return ""
        jar = http.cookies.SimpleCookie()
        try:
            jar.load(raw)
        except Exception:
            return ""
        morsel = jar.get(COOKIE_NAME)
        return morsel.value if morsel else ""

    def is_authorized(self, headers, query_token=""):
        if not self.enabled:
            return True
        auth_hdr = headers.get("Authorization", "")
        if auth_hdr.lower().startswith("bearer "):
            tok = auth_hdr[7:].strip()
            if self.verify_api_token(tok) or self.verify_session(tok):
                return True
        x_hdr = headers.get("X-Auth-Token", "") or headers.get("X-API-Key", "")
        if x_hdr and self.verify_api_token(x_hdr):
            return True
        if query_token and self.verify_api_token(query_token):
            return True
        sess = self.cookie_from_headers(headers)
        return self.verify_session(sess)

    def make_set_cookie(self, token, secure=False):
        parts = [f"{COOKIE_NAME}={token}", "Path=/", "HttpOnly", "SameSite=Lax", f"Max-Age={self.ttl_s}"]
        if secure:
            parts.append("Secure")
        return "; ".join(parts)

    def make_clear_cookie(self):
        return f"{COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
