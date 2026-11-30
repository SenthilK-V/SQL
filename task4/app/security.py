import hashlib
import hmac

from fastapi import Header, HTTPException

from .config import api_key, webhook_secret


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """401 when the header is missing, 403 when it is wrong."""
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header")
    if not hmac.compare_digest(x_api_key.encode(), api_key().encode()):
        raise HTTPException(status_code=403, detail="Invalid API key")


def sign(body: bytes, secret: str | None = None) -> str:
    secret = secret or webhook_secret()
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def verify_signature(body: bytes, header: str | None) -> bool:
    if not header:
        return False
    return hmac.compare_digest(sign(body), header)
