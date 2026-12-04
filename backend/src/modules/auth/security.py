"""Password hashing and JWT access tokens."""
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from core.config import settings

MAX_PASSWORD_BYTES = 72  # bcrypt ignores (and bcrypt>=5 rejects) anything longer
MIN_PASSWORD_CHARS = 10

# Hash of a throwaway value, checked when the user does not exist so that
# "unknown user" and "wrong password" take about the same time.
_DUMMY_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt())


def hash_password(password: str) -> str:
    raw = password.encode()
    if len(password) < MIN_PASSWORD_CHARS:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_CHARS} characters")
    if len(raw) > MAX_PASSWORD_BYTES:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_BYTES} bytes")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str | None) -> bool:
    raw = password.encode()
    if len(raw) > MAX_PASSWORD_BYTES:
        return False
    target = password_hash.encode() if password_hash else _DUMMY_HASH
    try:
        ok = bcrypt.checkpw(raw, target)
    except ValueError:  # malformed stored hash
        return False
    return ok and password_hash is not None


def create_access_token(user_id: str) -> tuple[str, int]:
    """Return (signed token, lifetime in seconds)."""
    now = datetime.now(timezone.utc)
    ttl = timedelta(minutes=settings.access_token_ttl_minutes)
    claims = {"sub": user_id, "jti": uuid.uuid4().hex, "iat": now, "exp": now + ttl}
    token = jwt.encode(
        claims, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm
    )
    return token, int(ttl.total_seconds())


def decode_token(token: str) -> dict:
    """Verify signature and expiry. Raises jwt.PyJWTError on any problem."""
    return jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=[settings.jwt_algorithm],  # pinned: never trust the token's own "alg"
        options={"require": ["exp", "sub", "jti"]},
    )
