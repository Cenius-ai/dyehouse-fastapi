"""The require_user guard on every private route, and CSRF rejection."""

from __future__ import annotations

import pytest
from conftest import DEMO_EMAIL, csrf_token

PRIVATE_PATHS = [
    "/dashboard",
    "/recipes",
    "/recipes/new",
    "/swatches",
    "/swatches/new",
]


@pytest.mark.parametrize("path", PRIVATE_PATHS)
def test_private_pages_redirect_to_sign_in_with_a_next_target(client, path):
    response = client.get(path, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == f"/login?next={path}"
    assert "Dashboard" not in response.text


def test_private_pages_redirect_unknown_ids_too(client):
    response = client.get("/recipes/1", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login?next=/recipes/1"


def test_a_tampered_session_cookie_is_rejected(client):
    client.cookies.set("dyehouse_session", "not-a-signed-session-cookie")
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login?next=/dashboard")
    assert DEMO_EMAIL not in response.text


def test_post_without_a_csrf_token_is_rejected_and_writes_nothing(demo_client):
    before = demo_client.get("/dashboard").text
    response = demo_client.post(
        "/recipes",
        data={"name": "Forged recipe", "plant_source": "Weld", "fibre_type": "Wool",
              "fibre_weight_g": "100", "mordant_type": "Alum (potassium aluminium sulfate)",
              "mordant_ratio_pct": "20", "dye_time_min": "60", "temperature_c": "60"},
    )
    assert response.status_code == 400
    assert "Your session expired" in response.text

    library = demo_client.get("/recipes")
    assert "Forged recipe" not in library.text
    assert "Forged recipe" not in before


def test_post_with_a_mismatched_csrf_token_is_rejected(demo_client):
    response = demo_client.post(
        "/logout",
        data={"csrf_token": "definitely-not-the-session-token"},
        follow_redirects=False,
    )
    assert response.status_code == 400
    # the session survives: the guard still lets the dashboard through
    assert demo_client.get("/dashboard").status_code == 200


def test_a_malformed_id_renders_the_styled_page_not_json(demo_client):
    response = demo_client.get("/recipes/not-a-number")
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert "That request did not go through" in response.text
    assert "{" not in response.text.split("</title>", 1)[0]


def test_every_rendered_form_carries_a_hidden_csrf_field(demo_client):
    body = demo_client.get("/recipes/new").text
    assert 'type="hidden" name="csrf_token" value="' in body
    token = csrf_token(body)
    assert len(token) > 20
