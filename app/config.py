"""Runtime configuration.

Every setting has a working development default so a fresh clone boots with no
environment file at all (see README/INSTALL.md and .env.example). Production
deployments override the values through the environment.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger("dyehouse.config")

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Read a simple KEY=value .env file without pulling in a dependency.

    Values already present in the real environment win, and empty values are
    ignored so the documented defaults below keep working.
    """
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value:
            os.environ.setdefault(key, value)


_load_dotenv(BASE_DIR / ".env")

# Development fallback for the cookie signing key. It is deliberately obvious,
# clearly namespaced as a dev value and is never used when SESSION_SECRET is set.
DEV_SESSION_SECRET = "cenius-dev-7d41b0c9e2a35f68"

SESSION_SECRET = os.getenv("SESSION_SECRET") or DEV_SESSION_SECRET
USING_DEV_SESSION_SECRET = SESSION_SECRET == DEV_SESSION_SECRET

SESSION_COOKIE = "dyehouse_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 14  # two weeks

# SQLite lives inside the project tree; relative overrides resolve from BASE_DIR.
DEFAULT_DB_PATH = BASE_DIR / "app" / "db" / "dyehouse.db"
DEFAULT_UPLOAD_DIR = BASE_DIR / "uploads"

# bcrypt cost factor for password hashing (2**rounds iterations). 12 is the
# production default; the test suite lowers it through the environment.
def _bcrypt_rounds() -> int:
    raw = os.getenv("DYEHOUSE_BCRYPT_ROUNDS", "12")
    try:
        return max(4, min(16, int(raw)))
    except ValueError:
        logger.warning("DYEHOUSE_BCRYPT_ROUNDS=%r is not a number; using 12", raw)
        return 12


BCRYPT_ROUNDS = _bcrypt_rounds()

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB per photo, enforced before any write
ALLOWED_IMAGE_TYPES = ("image/png", "image/jpeg")
ALLOWED_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg")

# Multipart parsing ceiling: a little above our own cap so an oversized upload
# still reaches the validator and gets the friendly inline error.
FORM_MAX_PART_BYTES = MAX_UPLOAD_BYTES + 2 * 1024 * 1024

# List views never render more than this many rows.
LIST_LIMIT = 200
RAIL_LIMIT = 60


def _resolve_path(raw: str | None, default: Path) -> Path:
    if not raw:
        return default
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    return candidate


DB_PATH = _resolve_path(os.getenv("DYEHOUSE_DB_PATH"), DEFAULT_DB_PATH)
UPLOAD_DIR = _resolve_path(os.getenv("DYEHOUSE_UPLOAD_DIR"), DEFAULT_UPLOAD_DIR)
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()


def warn_about_dev_secrets() -> None:
    """Log loud, non-fatal warnings about development defaults in use."""
    if USING_DEV_SESSION_SECRET:
        logger.warning(
            "SESSION_SECRET is not set - using the documented development key. "
            "Set SESSION_SECRET (see .env.example) before exposing this app."
        )
