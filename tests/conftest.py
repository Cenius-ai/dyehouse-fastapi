"""Test fixtures.

A throwaway SQLite file and upload directory are created for the whole session
before the app is imported, so the suite never touches the developer's data and
never opens a network connection.
"""

from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path

import pytest

TMP_ROOT = Path(tempfile.mkdtemp(prefix="dyehouse-tests-"))
UPLOAD_DIR = TMP_ROOT / "uploads"

import os  # noqa: E402  (kept beside the paths it configures)

os.environ["DYEHOUSE_DB_PATH"] = str(TMP_ROOT / "test.db")
os.environ["DYEHOUSE_UPLOAD_DIR"] = str(UPLOAD_DIR)
os.environ.setdefault("SESSION_SECRET", "test-session-secret-not-for-production")
os.environ.setdefault("DYEHOUSE_BCRYPT_ROUNDS", "4")  # keeps the suite quick; production default is 12

from fastapi.testclient import TestClient  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.imaging import weave_png  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Recipe, Swatch, User  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.seed import seed_if_empty  # noqa: E402
from app.constants import PLANT_SOURCES  # noqa: E402

DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"
DEMO_DISPLAY_NAME = "Cenius Field Notes"

PRODUCT_DEMO_EMAIL = "demo@dyehouse.test"
PRODUCT_DEMO_PASSWORD = "dyehouse123"
PRODUCT_DEMO_DISPLAY_NAME = "Dyehouse Demo"

EXTRA_PASSWORD = "workshop-passphrase"
EXTRA_EMAIL = "rae@example.com"


def csrf_token(html: str) -> str:
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, "the rendered page carries no CSRF token"
    return match.group(1)


def main_pane(html: str) -> str:
    """The right-hand pane only: the middle rail deliberately lists everything."""
    marker = '<main class="mainpane"'
    assert marker in html, "no main pane in the rendered page"
    return html.split(marker, 1)[1]


def detail_photo_filename(html: str) -> str:
    """The stored filename of the full-size photo on a swatch detail page."""
    match = re.search(r'swatchfigure">\s*<img src="/uploads/([^"]+)"', html, re.S)
    assert match, "the swatch detail page shows no photo"
    return match.group(1)


def png_bytes(colour: str = "#a8402f") -> bytes:
    return weave_png(colour, width=48, height=36)


def jpeg_bytes(padding: int = 0) -> bytes:
    """A minimal but real JPEG (SOI + APP0 + EOI), optionally padded in size."""
    body = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    return body + (b"\x00" * padding) + b"\xff\xd9"


def create_user(email: str, display_name: str = "Workshop dyer") -> int:
    """Get-or-create a second account so tests stay independent of each other."""
    with SessionLocal() as session:
        existing = session.query(User).filter(User.email == email.lower()).one_or_none()
        if existing is not None:
            return existing.id
        user = User(
            email=email.lower(),
            username=email.split("@")[0].lower(),
            display_name=display_name,
            password_hash=hash_password(EXTRA_PASSWORD),
            role="member",
        )
        session.add(user)
        session.commit()
        return user.id


def create_recipe(user_id: int, name: str = "Test madder bath") -> int:
    with SessionLocal() as session:
        recipe = Recipe(
            user_id=user_id,
            name=name,
            plant_source=PLANT_SOURCES[0]["name"],
            fibre_type="Wool",
            fibre_weight_g=100.0,
            mordant_type="Alum (potassium aluminium sulfate)",
            mordant_ratio_pct=20.0,
            dye_method="1. Mordant.\n2. Dye.",
            dye_time_min=60,
            temperature_c=60,
            notes="",
        )
        session.add(recipe)
        session.commit()
        return recipe.id


def swatch_count() -> int:
    with SessionLocal() as session:
        return session.query(Swatch).count()


def photo_count() -> int:
    return len(list(UPLOAD_DIR.glob("*.png"))) + len(list(UPLOAD_DIR.glob("*.jpg")))


@pytest.fixture(scope="session", autouse=True)
def seeded_database():
    """Create the schema and the demo library once for the whole session."""
    init_db()
    seed_if_empty()
    yield
    shutil.rmtree(TMP_ROOT, ignore_errors=True)


@pytest.fixture
def client():
    """A fresh browser session per test (the database itself is shared)."""
    with TestClient(app) as test_client:
        yield test_client


def sign_in(client: TestClient, email: str = DEMO_EMAIL, password: str = DEMO_PASSWORD,
            next_path: str | None = None):
    page = client.get("/login")
    data = {"csrf_token": csrf_token(page.text), "email": email, "password": password}
    if next_path:
        data["next"] = next_path
    return client.post("/login", data=data, follow_redirects=False)


@pytest.fixture
def demo_client():
    """A browser session already signed in as the seeded demo dyer."""
    with TestClient(app) as test_client:
        response = sign_in(test_client)
        assert response.status_code == 303, "the demo credential must sign in"
        yield test_client


@pytest.fixture
def other_user():
    """A second account with its own private library."""
    user_id = create_user(EXTRA_EMAIL)
    return {"id": user_id, "email": EXTRA_EMAIL, "password": EXTRA_PASSWORD}


@pytest.fixture
def other_client(other_user):
    """A separate browser session signed in as the second account."""
    with TestClient(app) as test_client:
        response = sign_in(test_client, other_user["email"], other_user["password"])
        assert response.status_code == 303
        yield test_client
