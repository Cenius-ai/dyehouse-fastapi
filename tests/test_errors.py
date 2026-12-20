"""Styled error pages: 400, 403, 404 and 500 all have their own template."""

from __future__ import annotations

import pytest
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request

from app.main import app, error_template_for, handle_http_exception, handle_unexpected


def _request(path: str = "/dashboard", user_id: int | None = None) -> Request:
    """A real Request for the handler tests; SessionMiddleware supplies scope['session']."""
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "query_string": b"",
            "root_path": "",
            "headers": [],
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
            "app": app,
            "session": {"user_id": user_id} if user_id else {},
            "router": app.router,
        }
    )


def test_every_error_status_maps_to_its_own_template():
    assert error_template_for(400) == "errors/400.html"
    assert error_template_for(403) == "errors/403.html"
    assert error_template_for(404) == "errors/404.html"
    assert error_template_for(500) == "errors/500.html"
    assert error_template_for(418) == "errors/500.html"  # anything unlisted falls back


@pytest.mark.asyncio
async def test_forbidden_renders_the_403_page():
    response = await handle_http_exception(_request(), StarletteHTTPException(status_code=403))
    body = response.body.decode()
    assert response.status_code == 403
    assert "403" in body
    assert "That is not yours to open" in body
    assert 'href="/login"' in body, "a signed-out visitor is offered the sign-in card"


@pytest.mark.asyncio
async def test_forbidden_offers_the_dashboard_to_a_signed_in_dyer():
    response = await handle_http_exception(
        _request(user_id=1), StarletteHTTPException(status_code=403)
    )
    body = response.body.decode()
    assert response.status_code == 403
    assert 'href="/dashboard"' in body
    assert 'href="/recipes"' in body


@pytest.mark.asyncio
async def test_not_found_renders_the_404_page():
    response = await handle_http_exception(_request("/nope"), StarletteHTTPException(status_code=404))
    body = response.body.decode()
    assert response.status_code == 404
    assert "404" in body
    assert "That page is not in the dye shed" in body


@pytest.mark.asyncio
async def test_unexpected_failure_renders_the_500_page_with_a_retry():
    response = await handle_unexpected(_request("/recipes"), RuntimeError("dye pot exploded"))
    body = response.body.decode()
    assert response.status_code == 500
    assert "500" in body
    assert 'href="/recipes"' in body, "the retry link points back at the same route"
    assert "dye pot exploded" not in body, "internal detail never reaches the browser"


def test_the_live_app_serves_the_styled_pages(demo_client, client):
    missing = demo_client.get("/definitely-not-a-route")
    assert missing.status_code == 404
    assert "That page is not in the dye shed" in missing.text

    malformed = demo_client.get("/recipes/not-a-number")
    assert malformed.status_code == 400
    assert "That request did not go through" in malformed.text

    stale = demo_client.post("/recipes", data={"name": "no token"})
    assert stale.status_code == 400
    assert "Your session expired - please try again." in stale.text

    assert client.get("/uploads/anything.png", follow_redirects=False).status_code == 303
