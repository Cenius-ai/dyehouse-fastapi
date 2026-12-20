"""Photo serving: only the owner, only inside uploads/, never a traversal."""

from __future__ import annotations

import re

from conftest import UPLOAD_DIR, csrf_token, create_recipe, detail_photo_filename, png_bytes


def test_the_owner_receives_the_photo_bytes(demo_client):
    html = demo_client.get("/swatches/1").text
    filename = detail_photo_filename(html)

    response = demo_client.get(f"/uploads/{filename}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["content-disposition"].startswith("inline;")
    assert response.content == (UPLOAD_DIR / filename).read_bytes()


def test_every_photo_in_my_archive_is_a_real_png_and_is_served(demo_client):
    names = set(re.findall(r"/uploads/([0-9a-f]{32}\.png)", demo_client.get("/swatches").text))
    assert len(names) >= 6, "the seeded archive should hold at least six photos"
    for name in names:
        data = (UPLOAD_DIR / name).read_bytes()
        assert data.startswith(b"\x89PNG\r\n\x1a\n"), name
        assert data[12:16] == b"IHDR", name
        assert demo_client.get(f"/uploads/{name}").status_code == 200


def test_another_account_gets_a_404_instead_of_the_photo(demo_client, other_client):
    filename = detail_photo_filename(demo_client.get("/swatches/1").text)
    response = other_client.get(f"/uploads/{filename}", follow_redirects=False)
    assert response.status_code == 404


def test_unknown_filenames_are_a_404(demo_client):
    assert demo_client.get("/uploads/deadbeefdeadbeefdeadbeefdeadbeef.png").status_code == 404
    assert demo_client.get("/uploads/not-a-stored-name.png").status_code == 404


def test_path_traversal_attempts_never_read_outside_uploads(demo_client):
    for attempt in [
        "/uploads/..%2F..%2Fapp%2Fdb%2Fdyehouse.db",
        "/uploads/%2e%2e%2f%2e%2e%2fetc%2fpasswd",
        "/uploads/....//app/db/dyehouse.db",
        "/uploads/.env",
    ]:
        response = demo_client.get(attempt, follow_redirects=False)
        assert response.status_code == 404, attempt


def test_a_signed_out_visitor_is_sent_to_sign_in(demo_client, client):
    filename = detail_photo_filename(demo_client.get("/swatches/1").text)
    response = client.get(f"/uploads/{filename}", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == f"/login?next=/uploads/{filename}"


def test_a_photo_owned_by_another_account_is_never_served(other_client, other_user, demo_client):
    recipe_id = create_recipe(other_user["id"], "Their walnut bath")
    page = other_client.get("/swatches/new").text
    response = other_client.post(
        "/swatches",
        data={
            "csrf_token": csrf_token(page),
            "title": "Their walnut swatch",
            "colour_name": "Chestnut",
            "colour_family": "Brown",
            "dyed_on": "2026-02-02",
            "notes": "",
            "recipe_id": str(recipe_id),
        },
        files={"photo": ("their.png", png_bytes("#6b4a2c"), "image/png")},
        follow_redirects=False,
    )
    assert response.status_code == 303
    their_filename = detail_photo_filename(
        other_client.get(response.headers["location"]).text
    )
    assert other_client.get(f"/uploads/{their_filename}").status_code == 200
    assert demo_client.get(f"/uploads/{their_filename}").status_code == 404
