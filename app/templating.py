"""Jinja2 environment, template filters and the shared page context."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app import config
from app.constants import (
    COLOUR_FAMILIES,
    FIBRE_TYPES,
    MORDANT_TYPES,
    PLANT_SOURCES,
    RECIPE_SORTS,
    SWATCH_SORTS,
    colour_family_for,
    plant_colour,
    plant_slug,
)
from app.security import session_csrf_token

templates = Jinja2Templates(directory=str(config.BASE_DIR / "templates"))


def _format_day(value: date | datetime | None) -> str:
    if value is None:
        return "—"
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime("%d %b %Y").lstrip("0")


def _format_stamp(value: datetime | None) -> str:
    if value is None:
        return "—"
    return f"{_format_day(value)}, {value.strftime('%H:%M')}"


def _format_number(value: Any, places: int = 1) -> str:
    try:
        return f"{float(value):.{places}f}"
    except (TypeError, ValueError):
        return "—"


def _format_minutes(value: Any) -> str:
    try:
        total = int(value)
    except (TypeError, ValueError):
        return "—"
    if total < 60:
        return f"{total} min"
    hours, minutes = divmod(total, 60)
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"


templates.env.filters["day"] = _format_day
templates.env.filters["stamp"] = _format_stamp
templates.env.filters["number"] = _format_number
templates.env.filters["minutes"] = _format_minutes
templates.env.globals.update(
    plant_sources=PLANT_SOURCES,
    colour_families=COLOUR_FAMILIES,
    fibre_types=FIBRE_TYPES,
    mordant_types=MORDANT_TYPES,
    recipe_sorts=RECIPE_SORTS,
    swatch_sorts=SWATCH_SORTS,
    plant_colour=plant_colour,
    plant_slug=plant_slug,
    colour_family_for=colour_family_for,
    max_upload_mb=config.MAX_UPLOAD_BYTES // (1024 * 1024),
    product_name="Dyehouse",
)


def active_section(path: str) -> str:
    """Which nav item a path belongs to (drives aria-current)."""
    for section, prefix in (
        ("recipes", "/recipes"),
        ("swatches", "/swatches"),
        ("dashboard", "/dashboard"),
    ):
        if path == prefix or path.startswith(prefix + "/"):
            return section
    return ""


def set_flash(request: Request, message: str, level: str = "ok") -> None:
    request.session["flash"] = {"message": message, "level": level}


def page_context(request: Request, *, user: Any = None, **extra: Any) -> dict[str, Any]:
    """Everything every template needs: request, viewer, CSRF token, flash."""
    flash = request.session.pop("flash", None)
    context: dict[str, Any] = {
        "request": request,
        "user": user,
        "csrf_token": session_csrf_token(request),
        "flash": flash,
        "active": active_section(request.url.path),
        "current_path": request.url.path,
    }
    context.update(extra)
    return context


def render(request: Request, template_name: str, *, user: Any = None, **extra: Any) -> HTMLResponse:
    return templates.TemplateResponse(
        request, template_name, page_context(request, user=user, **extra)
    )
