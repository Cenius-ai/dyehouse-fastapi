"""Account routes: sign up, sign in and sign out."""

from __future__ import annotations

import logging
import re
import unicodedata

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app import throttle
from app.deps import get_session, optional_user, verify_csrf
from app.forms import text
from app.models import User
from app.security import hash_password, sign_in, sign_out, verify_password
from app.templating import render, set_flash

logger = logging.getLogger("dyehouse.auth")

router = APIRouter()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+$")
MIN_PASSWORD_LENGTH = 8

# A structurally valid hash nothing can match, verified against for unknown
# emails so a failed sign-in costs the same work either way.
DUMMY_HASH = "pbkdf2_sha256$240000$" + "0" * 32 + "$" + "0" * 64

INVALID_CREDENTIALS = "Email or password is incorrect."


def safe_next(value: str | None, default: str = "/dashboard") -> str:
    """Only same-site absolute paths are accepted as a post-login destination."""
    candidate = (value or "").strip()
    if not candidate.startswith("/") or candidate.startswith("//"):
        return default
    if "\\" in candidate or "\n" in candidate or "\r" in candidate:
        return default
    return candidate


def form_string(form, name: str) -> str:
    value = form.get(name)
    return value if isinstance(value, str) else ""


def find_user_by_login(session: Session, identifier: str) -> User | None:
    lowered = identifier.strip().lower()
    if not lowered:
        return None
    return session.scalar(select(User).where(or_(User.email == lowered, User.username == lowered)))


def _username_from_email(session: Session, email: str) -> str:
    local = email.split("@", 1)[0]
    ascii_local = unicodedata.normalize("NFKD", local).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_local.lower()).strip("-")[:40] or "dyer"
    candidate = slug
    suffix = 2
    while session.scalar(select(func.count()).select_from(User).where(User.username == candidate)):
        candidate = f"{slug}-{suffix}"
        suffix += 1
    return candidate


def _client_key(request: Request, identifier: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{host}:{identifier.strip().lower()}"


@router.get("/login")
async def login_form(
    request: Request,
    next: str = "/dashboard",
    user: User | None = Depends(optional_user),
):
    if user is not None:
        return RedirectResponse(safe_next(next), status_code=303)
    notice = "Sign in to continue to the page you asked for." if next != "/dashboard" else ""
    return render(
        request,
        "auth/login.html",
        user=None,
        next_path=safe_next(next),
        email="",
        errors={},
        notice=notice,
    )


@router.post("/login", dependencies=[Depends(verify_csrf)])
async def login_submit(request: Request, session: Session = Depends(get_session)):
    form = await request.form()
    # The one-click demo button posts demo_email / demo_password so the page holds
    # exactly one input[name=email] and one input[name=password].
    email = text(form, "email", 255) or text(form, "demo_email", 255)
    password = form_string(form, "password") or form_string(form, "demo_password")
    next_path = safe_next(form_string(form, "next") or None)

    def failed(message: str):
        return render(
            request,
            "auth/login.html",
            user=None,
            next_path=next_path,
            email=email,
            errors={"form": message},
            notice="",
        )

    if not email or not password:
        return failed("Enter your email and password.")

    key = _client_key(request, email)
    if throttle.is_blocked(key):
        return failed("Too many attempts. Wait a few minutes, then try again.")

    user = find_user_by_login(session, email)
    if user is None or not verify_password(password, user.password_hash):
        if user is None:
            verify_password(password, DUMMY_HASH)
        throttle.register_failure(key)
        logger.info("failed sign-in for %r", email.lower())
        return failed(INVALID_CREDENTIALS)

    throttle.clear(key)
    sign_in(request, user)
    logger.info("signed in user %s", user.id)
    return RedirectResponse(next_path, status_code=303)


@router.get("/signup")
async def signup_form(request: Request, user: User | None = Depends(optional_user)):
    if user is not None:
        return RedirectResponse("/dashboard", status_code=303)
    return render(request, "auth/signup.html", user=None, values={}, errors={})


@router.post("/signup", dependencies=[Depends(verify_csrf)])
async def signup_submit(request: Request, session: Session = Depends(get_session)):
    form = await request.form()
    values = {
        "display_name": text(form, "display_name", 120),
        "email": text(form, "email", 255).lower(),
    }
    password = form_string(form, "password")
    confirm = form_string(form, "password_confirm")

    errors: dict[str, str] = {}
    if len(values["display_name"]) < 2:
        errors["display_name"] = "Enter the name you would like your records filed under."
    if not EMAIL_RE.match(values["email"]):
        errors["email"] = "Enter an email address in the form name@example.com."
    elif session.scalar(select(func.count()).select_from(User).where(User.email == values["email"])):
        errors["email"] = "That email is already registered - sign in instead."
    if len(password) < MIN_PASSWORD_LENGTH:
        errors["password"] = f"Use at least {MIN_PASSWORD_LENGTH} characters."
    if password != confirm:
        errors["password_confirm"] = "The two passwords do not match."

    if errors:
        return render(request, "auth/signup.html", user=None, values=values, errors=errors)

    user = User(
        email=values["email"],
        username=_username_from_email(session, values["email"]),
        display_name=values["display_name"],
        password_hash=hash_password(password),
        role="member",
    )
    session.add(user)
    session.commit()

    sign_in(request, user)
    set_flash(request, "Your private dye library is ready.")
    logger.info("created account %s", user.id)
    return RedirectResponse("/dashboard", status_code=303)


@router.post("/logout", dependencies=[Depends(verify_csrf)])
async def logout(request: Request):
    sign_out(request)
    return RedirectResponse("/login", status_code=303)
