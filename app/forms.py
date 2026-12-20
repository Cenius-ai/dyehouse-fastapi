"""Helpers for reading HTML form values without trusting them."""

from __future__ import annotations

from datetime import date, datetime

from starlette.datastructures import FormData


def raw(form: FormData, name: str) -> str:
    value = form.get(name)
    return value.strip() if isinstance(value, str) else ""


def text(form: FormData, name: str, limit: int) -> str:
    return raw(form, name)[:limit]


def number(form: FormData, name: str) -> float | None:
    value = raw(form, name)
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def integer(form: FormData, name: str) -> int | None:
    value = raw(form, name)
    if not value:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def day(form: FormData, name: str) -> date | None:
    value = raw(form, name)
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None
