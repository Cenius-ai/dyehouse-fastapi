"""A tiny in-process throttle for sign-in attempts.

No external cache or store is used: failures are counted per client/email key in
process memory and pruned by a rolling window. It slows credential stuffing
without adding infrastructure.
"""

from __future__ import annotations

import time

MAX_ATTEMPTS = 8
WINDOW_SECONDS = 300
MAX_TRACKED_KEYS = 2048

_failures: dict[str, list[float]] = {}


def _prune(stamps: list[float], now: float) -> list[float]:
    return [stamp for stamp in stamps if now - stamp < WINDOW_SECONDS]


def is_blocked(key: str) -> bool:
    now = time.monotonic()
    stamps = _prune(_failures.get(key, []), now)
    if stamps:
        _failures[key] = stamps
    else:
        _failures.pop(key, None)
    return len(stamps) >= MAX_ATTEMPTS


def register_failure(key: str) -> None:
    now = time.monotonic()
    if len(_failures) > MAX_TRACKED_KEYS:
        _failures.clear()
    _failures[key] = _prune(_failures.get(key, []), now) + [now]


def clear(key: str) -> None:
    _failures.pop(key, None)
