"""Zero-dependency HS256 JWT minting for LiveKit client rooms."""
import base64
import hashlib
import hmac
import json
import time


def _b64u(raw_bytes):
    return base64.urlsafe_b64encode(raw_bytes).decode("ascii").rstrip("=")


def create_access_token(api_key, api_secret, identity, room="izgiv-live",
                        metadata=None, ttl_s=3600):
    """Mint a LiveKit AccessToken JWT using Python stdlib only."""
    if not api_key or not api_secret:
        raise ValueError("LIVEKIT_API_KEY and LIVEKIT_API_SECRET required")
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "iss": str(api_key),
        "sub": str(identity),
        "nbf": now - 10,
        "exp": now + int(ttl_s),
        "video": {
            "roomJoin": True,
            "room": str(room),
            "canPublish": True,
            "canSubscribe": True,
            "canPublishData": True,
        },
    }
    if metadata is not None:
        payload["metadata"] = metadata if isinstance(metadata, str) else json.dumps(metadata)
    signing_input = (
        _b64u(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        + "."
        + _b64u(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    )
    sig = hmac.new(str(api_secret).encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return signing_input + "." + _b64u(sig)
