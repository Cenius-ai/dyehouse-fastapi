"""Dyehouse application entry point.

Run it with:
    uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"

Boot path: create the schema, seed the demo library when the database is empty,
then serve. No environment file and no manual migrate step are required.
"""

from __future__ import annotations

import logging
import re
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app import config
from app.db import SessionLocal, init_db
from app.deps import get_session, login_url_for, optional_user
from app.exceptions import AuthRequired, CsrfExpired, FormRejected
from app.models import User
from app.routers import auth, dashboard, recipes, swatches, uploads
from app.routers.dashboard import dashboard_page
from app.security import user_from_session
from app.seed import seed_if_empty
from app.storage import ensure_upload_dir
from app.templating import render

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger("dyehouse")

REDIRECT_STATUSES = {301, 302, 303, 307, 308}

# Every HTTP error has its own styled template.
ERROR_TEMPLATES = {
    400: "errors/400.html",
    403: "errors/403.html",
    404: "errors/404.html",
    500: "errors/500.html",
}


def error_template_for(status_code: int) -> str:
    """The template that renders a status code (anything unlisted falls back to 500)."""
    return ERROR_TEMPLATES.get(status_code, "errors/500.html")


# Client-side mistakes are answered with the 400 page and a sentence a person can act on.
REQUEST_ERRORS = {
    400: "That form did not arrive in one piece - please try again.",
    405: "That address does not accept this kind of request.",
    413: "That upload is bigger than this app accepts.",
    415: "That file type is not supported here.",
    422: "Some of what was sent could not be understood - please check the form.",
}

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "img-src 'self' data:; "
    "style-src 'self'; "
    "script-src 'self'; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "form-action 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'"
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    config.warn_about_dev_secrets()
    init_db()
    ensure_upload_dir()
    counts = seed_if_empty()
    if counts:
        logger.info(
            "seeded demo library: %d user, %d recipes, %d swatches",
            counts["users"],
            counts["recipes"],
            counts["swatches"],
        )
    logger.info("Dyehouse ready. Demo sign-in: cenius@cenius.ai / cenius")
    yield


app = FastAPI(
    title="Dyehouse",
    version="1.0.0",
    description=(
        "Dyehouse keeps a natural dyer's plant-dye recipes, works out mordant "
        "quantities from fibre weight, and archives colour swatches with photos. "
        "Every screen is a server-rendered HTML page answered with a 303 after a "
        "form POST."
    ),
    lifespan=lifespan,
    docs_url=None,      # the bundled Swagger UI loads its assets from a CDN; see GET /docs below
    redoc_url=None,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=config.SESSION_SECRET,
    session_cookie=config.SESSION_COOKIE,
    max_age=config.SESSION_MAX_AGE_SECONDS,
    same_site="lax",
    https_only=False,
)

app.mount("/static", StaticFiles(directory=str(config.BASE_DIR / "static")), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
    response.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
    return response


def _viewer(request: Request) -> User | None:
    """The signed-in user for error pages, without borrowing a request session."""
    session = SessionLocal()
    try:
        return user_from_session(request, session)
    finally:
        session.close()


def _error_page(request: Request, template: str, status_code: int, **extra):
    response = render(request, template, user=_viewer(request), **extra)
    response.status_code = status_code
    return response


@app.exception_handler(AuthRequired)
async def handle_auth_required(request: Request, _exc: AuthRequired):
    return RedirectResponse(login_url_for(request), status_code=303)


@app.exception_handler(CsrfExpired)
async def handle_csrf_expired(request: Request, exc: CsrfExpired):
    return _error_page(request, "errors/400.html", 400, message=exc.message)


@app.exception_handler(FormRejected)
async def handle_form_rejected(request: Request, exc: FormRejected):
    return _error_page(request, "errors/400.html", 400, message=exc.message)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    """A path or query value that cannot be parsed gets the styled page, never raw JSON."""
    logger.info("validation error on %s: %s", request.url.path, exc.errors()[:1])
    return _error_page(
        request,
        "errors/400.html",
        400,
        message=(
            "Part of that address was not a value Dyehouse understands - "
            "check the link or use the navigation rail."
        ),
    )


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(request: Request, exc: StarletteHTTPException):
    if exc.status_code in REDIRECT_STATUSES:
        location = (exc.headers or {}).get("Location", "/")
        return RedirectResponse(location, status_code=exc.status_code)
    if exc.status_code in (403, 404):
        return _error_page(request, error_template_for(exc.status_code), exc.status_code)
    friendly = REQUEST_ERRORS.get(exc.status_code)
    if friendly:
        logger.info("request rejected on %s: %s", request.url.path, exc.status_code)
        return _error_page(request, error_template_for(400), exc.status_code, message=friendly)
    logger.error("unexpected status %s on %s", exc.status_code, request.url.path)
    return _error_page(request, error_template_for(exc.status_code), exc.status_code)


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception):
    logger.exception("unhandled error on %s", request.url.path)
    return _error_page(request, "errors/500.html", 500)


@app.get("/", include_in_schema=False)
async def root(
    request: Request,
    user: User | None = Depends(optional_user),
    session: Session = Depends(get_session),
):
    """The front door: the public page when signed out, the dashboard when signed in."""
    if user is None:
        return render(request, "landing.html", user=None)
    return dashboard_page(request, user, session)


@app.get("/docs", include_in_schema=False)
async def route_index(request: Request, user: User | None = Depends(optional_user)):
    """A self-hosted route index: the same information as Swagger, with no CDN assets."""
    schema = app.openapi()
    grouped: dict[str, list[dict[str, object]]] = {}
    for path, operations in sorted(schema["paths"].items()):
        for method, spec in operations.items():
            tag = (spec.get("tags") or ["Other"])[0]
            grouped.setdefault(tag, []).append(
                {
                    "path": path,
                    "method": method.upper(),
                    "summary": spec.get("summary") or "",
                    "has_path_param": "{" in path,
                }
            )

    groups = [
        {
            "name": tag,
            "slug": re.sub(r"[^a-z0-9]+", "-", tag.lower()).strip("-"),
            "endpoints": sorted(items, key=lambda item: (item["path"], item["method"])),
        }
        for tag, items in sorted(grouped.items())
    ]
    return render(request, "docs.html", user=user, groups=groups)


@app.get("/health", include_in_schema=False)
async def health():
    return PlainTextResponse("ok")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(config.BASE_DIR / "static" / "favicon.svg", media_type="image/svg+xml")


app.include_router(auth.router, tags=["Accounts"])
app.include_router(dashboard.router, tags=["Library"])
app.include_router(recipes.router, tags=["Recipes"])
app.include_router(swatches.router, tags=["Colour archive"])
app.include_router(uploads.router, tags=["Photos"])
