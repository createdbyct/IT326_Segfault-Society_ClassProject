"""Sign-in tokens for the API.

After a successful login the API hands back a token: `<payload>.<signature>`
  payload   = base64url JSON {"sub": username, "exp": unix expiry time}
  signature = HMAC-SHA256 of the payload, signed with SECRET_KEY from backend/.env

The client sends it back on each request as `Authorization: Bearer <token>`.
The token only proves which username is calling; whether that user is still
logged in is decided by the Controller (Controller.logged_in_accounts).
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

from dotenv import load_dotenv

load_dotenv()  # read SECRET_KEY from backend/.env

TOKEN_TTL_SECONDS = 7 * 24 * 60 * 60  # a token is valid for a week

_secret = os.getenv("SECRET_KEY", "").strip()
if not _secret:
    # Fine for local development: tokens just stop working when the server restarts.
    print("SECRET_KEY isn't set in backend/.env, so sign-ins reset every time the server restarts.")
    _secret = secrets.token_hex(32)
SECRET_KEY = _secret.encode()


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:
    return _b64(hmac.new(SECRET_KEY, payload.encode(), hashlib.sha256).digest())


def create_token(username: str) -> str:
    payload = _b64(json.dumps({"sub": username, "exp": int(time.time()) + TOKEN_TTL_SECONDS}).encode())
    return f"{payload}.{_sign(payload)}"


def read_token(token: str) -> str | None:
    """The username inside a valid, unexpired token, otherwise None."""
    try:
        payload, signature = token.split(".")
        if not hmac.compare_digest(signature, _sign(payload)):
            return None
        data = json.loads(_unb64(payload))
        if int(data["exp"]) < time.time():
            return None
        return str(data["sub"])
    except (ValueError, KeyError, TypeError):
        return None
