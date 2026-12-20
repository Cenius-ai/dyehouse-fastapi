"""Accounts: sign-up, sign-in, sign-out and the demo credential."""

from __future__ import annotations

from sqlalchemy import select

from conftest import (
    DEMO_EMAIL,
    PRODUCT_DEMO_EMAIL,
    PRODUCT_DEMO_DISPLAY_NAME,
    PRODUCT_DEMO_PASSWORD,
    csrf_token,
    sign_in,
)
from app.db import SessionLocal
from app.models import User
from app.security import hash_password, verify_password


def test_root_renders_the_product_page_for_a_visitor(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Dyehouse" in response.text
    assert 'href="/login"' in response.text
    assert 'href="/signup"' in response.text
    assert "demo@dyehouse.test" in response.text


def test_root_renders_the_dashboard_when_signed_in(demo_client):
    response = demo_client.get("/")
    assert response.status_code == 200
    assert "Welcome back, Cenius Field Notes" in response.text
    assert "8 recipes · 6 swatches" in response.text


def test_sign_in_card_shows_the_demo_credentials(client):
    body = client.get("/login").text
    assert "Demo: demo@dyehouse.test / dyehouse123" in body
    assert "Platform demo: cenius@cenius.ai / cenius" in body


def test_the_product_demo_account_signs_in_to_a_filled_library(client):
    response = sign_in(client, PRODUCT_DEMO_EMAIL, PRODUCT_DEMO_PASSWORD)
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"

    dashboard = client.get("/dashboard").text
    assert PRODUCT_DEMO_DISPLAY_NAME in dashboard
    assert "8 recipes · 6 swatches" in dashboard
    assert "Madder root on alum wool" in client.get("/recipes").text


def test_demo_credential_signs_in_and_lands_on_the_dashboard(client):
    response = sign_in(client)
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"

    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert "Cenius Field Notes" in dashboard.text


def test_the_demo_button_signs_in_with_one_click(client):
    page = client.get("/login").text
    response = client.post(
        "/login",
        data={
            "csrf_token": csrf_token(page),
            "demo_email": "cenius@cenius.ai",
            "demo_password": "cenius",
            "next": "/dashboard",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"
    assert client.get("/dashboard").status_code == 200


def test_the_sign_in_card_has_exactly_one_email_and_password_field(client):
    page = client.get("/login").text
    assert page.count('name="email"') == 1
    assert page.count('name="password"') == 1


def test_deep_link_returns_to_the_requested_page_after_signing_in(client):
    bounced = client.get("/recipes", follow_redirects=False)
    assert bounced.status_code == 303
    assert bounced.headers["location"] == "/login?next=/recipes"

    assert "Sign in to continue" in client.get("/login?next=/recipes").text

    response = sign_in(client, next_path="/recipes")
    assert response.status_code == 303
    assert response.headers["location"] == "/recipes"
    assert client.get("/recipes").status_code == 200


def test_wrong_password_keeps_the_email_and_shows_one_message(client):
    response = sign_in(client, password="***REDACTED-SECRET***")
    assert response.status_code == 200
    assert response.text.count("Email or password is incorrect.") == 1
    assert 'value="cenius@cenius.ai"' in response.text


def test_unknown_email_gets_the_same_single_message(client):
    response = sign_in(client, email="nobody@example.com", password="whatever")
    assert response.status_code == 200
    assert response.text.count("Email or password is incorrect.") == 1


def test_sign_up_creates_the_account_and_signs_in(client):
    form = client.get("/signup").text
    response = client.post(
        "/signup",
        data={
            "csrf_token": csrf_token(form),
            "display_name": "Mira at the dye shed",
            "email": "mira@example.com",
            "password": "indigo-vat-2026",
            "password_confirm": "indigo-vat-2026",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"
    assert "Mira at the dye shed" in client.get("/dashboard").text


def test_sign_up_rejects_short_and_mismatched_passwords(client):
    form = client.get("/signup").text
    response = client.post(
        "/signup",
        data={
            "csrf_token": csrf_token(form),
            "display_name": "Shortcut Sam",
            "email": "sam@example.com",
            "password": "short",
            "password_confirm": "different",
        },
    )
    assert response.status_code == 200
    assert "Use at least 8 characters." in response.text
    assert "The two passwords do not match." in response.text
    assert "sam@example.com" in response.text  # everything typed is kept


def test_sign_up_rejects_an_email_that_already_exists(client):
    form = client.get("/signup").text
    response = client.post(
        "/signup",
        data={
            "csrf_token": csrf_token(form),
            "display_name": "Copycat",
            "email": DEMO_EMAIL,
            "password": "another-long-password",
            "password_confirm": "another-long-password",
        },
    )
    assert response.status_code == 200
    assert "That email is already registered" in response.text


def test_sign_out_clears_the_session(demo_client):
    token = csrf_token(demo_client.get("/dashboard").text)
    response = demo_client.post("/logout", data={"csrf_token": token}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"

    guarded = demo_client.get("/dashboard", follow_redirects=False)
    assert guarded.status_code == 303
    assert guarded.headers["location"].startswith("/login?next=/dashboard")


def test_passwords_are_stored_as_bcrypt_hashes():
    digest = hash_password("indigo-vat-2026")
    assert digest.startswith("$2b$")
    assert "indigo-vat-2026" not in digest
    assert verify_password("indigo-vat-2026", digest)
    assert not verify_password("Indigo-vat-2026", digest)
    assert not verify_password("indigo-vat-2026", "not-a-hash")
    assert not verify_password("", digest)


def test_seeded_hashes_are_bcrypt_and_carry_no_plaintext():
    with SessionLocal() as session:
        for email, password in (
            ("cenius@cenius.ai", "cenius"),
            (PRODUCT_DEMO_EMAIL, PRODUCT_DEMO_PASSWORD),
        ):
            user = session.scalar(select(User).where(User.email == email))
            assert user is not None, email
            assert user.password_hash.startswith("$2b$")
            assert password not in user.password_hash
            assert verify_password(password, user.password_hash)
