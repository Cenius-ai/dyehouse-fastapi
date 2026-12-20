"""Shared FastAPI dependencies: sessions, the private-route guard and CSRF.

Route handlers never declare Form/File parameters: the CSRF dependency parses the
body once with the app's own size ceiling and caches it on the request, so every
handler reads the same parsed form via `await request.form()`.
"""

from __future__ import annotations

from urllib.parse import quote

from fastapi import Depends, Request
from sqlalchemy.orm import Session
from starlette.formparsers import MultiPartException

from app import config
from app.db import get_session
from app.exceptions import AuthRequired, CsrfExpired, FormRejected
from app.models import User
from app.security import csrf_token_matches, user_from_session

__all__ = ["get_session", "require_user", "optional_user", "verify_csrf", "requested_path", "login_url_for"]


def requested_path(request: Request) -> str:
    path = request.url.path
    if request.url.query:
        return f"{path}?{request.url.query}"
    return path


def login_url_for(request: Request) -> str:
    return "/login?next=" + quote(requested_path(request), safe="/?=&-._~")


async def optional_user(
    request: Request, session: Session = Depends(get_session)
) -> User | None:
    return user_from_session(request, session)


async def require_user(request: Request, session: Session = Depends(get_session)) -> User:
    """Guard every private route: no session means a 303 to /login?next=..."""
    user = user_from_session(request, session)
    if user is None:
        raise AuthRequired(requested_path(request))
    return user


def _multipart_message(error: MultiPartException) -> str:
    detail = (getattr(error, "message", "") or "").lower()
    if "size" in detail:
        return "That upload is too large - images must be a PNG or JPEG under 5 MB."
    return "That form could not be read - please try again."


async def verify_csrf(request: Request) -> None:
    """Parse the body once and reject a missing or mismatched session token."""
    try:
        form = await request.form(max_part_size=config.FORM_MAX_PART_BYTES)
    except MultiPartException as error:
        raise FormRejected(_multipart_message(error)) from error
    token = form.get("csrf_token")
    if not csrf_token_matches(request, token if isinstance(token, str) else ""):
        raise CsrfExpired()
