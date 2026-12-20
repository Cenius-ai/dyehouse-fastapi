"""Password hashing, session helpers and CSRF tokens.

Passwords are stored as bcrypt hashes (per-password salt embedded in the hash, cost
factor from configuration) and are never written to a log or rendered anywhere. The
same functions are used by the seed script and by the sign-in route, so a seeded demo
account verifies exactly like a self-registered one.
"""

from __future__ import annotations

import hmac
import secrets
from typing import TYPE_CHECKING

import bcrypt

from app import config
from app.models import User

if TYPE_CHECKING:  # pragma: no cover - typing only
    from fastapi import Request
    from sqlalchemy.orm import Session

BCRYPT_PREFIXES = ("$2a$", "$2b$", "$2y$")
MAX_PASSWORD_BYTES = 72  # bcrypt reads at most 72 bytes and refuses longer input


def _prepare(password: str) -> bytes:
    """Encode a password, truncating at bcrypt's 72-byte ceiling."""
    return password.encode("utf-8")[:MAX_PASSWORD_BYTES]


def hash_password(password: str) -> str:
    """Hash a password with bcrypt at the configured cost factor."""
    if not password:
        raise ValueError("password must not be empty")
    salt = bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)
    return bcrypt.hashpw(_prepare(password), salt).decode("ascii")


def verify_password(password: str, stored: str | None) -> bool:
    """Constant-time verification; a malformed stored hash never raises."""
    if not password or not stored or not stored.startswith(BCRYPT_PREFIXES):
        return False
    try:
        return bcrypt.checkpw(_prepare(password), stored.encode("ascii", "ignore"))
    except ValueError:
        return False


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def session_csrf_token(request: "Request") -> str:
    """The CSRF token bound to the current session, created on first render."""
    token = request.session.get("csrf")
    if not isinstance(token, str) or not token:
        token = new_csrf_token()
        request.session["csrf"] = token
    return token


def csrf_token_matches(request: "Request", submitted: str) -> bool:
    expected = request.session.get("csrf")
    if not isinstance(expected, str) or not expected:
        return False
    return hmac.compare_digest(expected, submitted)


def sign_in(request: "Request", user: User) -> None:
    """Start a fresh session for the user (rotates the session, not just the id)."""
    request.session.clear()
    request.session["user_id"] = int(user.id)
    request.session["csrf"] = new_csrf_token()


def sign_out(request: "Request") -> None:
    request.session.clear()


def user_from_session(request: "Request", session: "Session") -> User | None:
    user_id = request.session.get("user_id")
    if not isinstance(user_id, int):
        return None
    return session.get(User, user_id)
