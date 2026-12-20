"""Colour swatches: validated uploads, detail, edit with ownership re-checks, delete."""

from __future__ import annotations

from conftest import (
    EXTRA_PASSWORD,
    UPLOAD_DIR,
    create_user,
    csrf_token,
    create_recipe,
    sign_in,
    detail_photo_filename,
    jpeg_bytes,
    main_pane,
    photo_count,
    png_bytes,
    swatch_count,
)

MAX_BYTES = 5 * 1024 * 1024


def swatch_form(client):
    page = client.get("/swatches/new")
    assert page.status_code == 200
    return csrf_token(page.text)


def post_swatch(client, recipe_id, filename="cloth.png", payload=None, **overrides):
    data = {
        "title": "Weld on linen, second run",
        "colour_name": "Clear yellow",
        "colour_family": "Yellow",
        "dyed_on": "2026-03-14",
        "notes": "Two dips.",
        "recipe_id": str(recipe_id),
    }
    data.update(overrides)
    declared = "image/jpeg" if filename.lower().endswith((".jpg", ".jpeg")) else (
        "text/plain" if filename.lower().endswith(".txt") else "image/png"
    )
    data["csrf_token"] = swatch_form(client)
    files = {"photo": (filename, payload if payload is not None else png_bytes(), declared)}
    return client.post("/swatches", data=data, files=files, follow_redirects=False)


def test_upload_stores_the_photo_and_shows_the_new_card(demo_client):
    before = photo_count()
    response = post_swatch(demo_client, recipe_id=1, title="Fresh weld swatch")
    assert response.status_code == 303
    location = response.headers["location"]
    assert location.startswith("/swatches/")

    assert photo_count() == before + 1

    detail = demo_client.get(location)
    assert detail.status_code == 200
    assert "Fresh weld swatch" in detail.text
    assert (UPLOAD_DIR / detail_photo_filename(detail.text)).exists()

    archive = demo_client.get("/swatches")
    assert "Fresh weld swatch" in archive.text
    assert "Clear yellow" in archive.text


def test_upload_accepts_a_jpeg(demo_client):
    response = post_swatch(
        demo_client, recipe_id=1, filename="cloth.jpg", payload=jpeg_bytes(1024 * 200)
    )
    assert response.status_code == 303


def test_a_text_file_is_rejected_and_nothing_is_written(demo_client):
    rows_before, files_before = swatch_count(), photo_count()
    response = post_swatch(
        demo_client, recipe_id=1, filename="notes.txt", payload=b"not an image at all"
    )
    assert response.status_code == 200
    assert "Images must be a PNG or JPEG under 5 MB." in response.text
    assert swatch_count() == rows_before
    assert photo_count() == files_before


def test_an_oversized_jpeg_is_rejected_and_nothing_is_written(demo_client):
    rows_before, files_before = swatch_count(), photo_count()
    oversize = jpeg_bytes(MAX_BYTES + 1024)
    response = post_swatch(demo_client, recipe_id=1, filename="huge.jpg", payload=oversize)
    assert response.status_code in (200, 400)
    assert swatch_count() == rows_before
    assert photo_count() == files_before


def test_a_recipe_that_is_not_mine_is_rejected(demo_client, other_client, other_user):
    their_recipe = create_recipe(other_user["id"], "Their weld bath")
    rows_before = swatch_count()

    response = post_swatch(demo_client, recipe_id=their_recipe)
    assert response.status_code == 200
    assert "Choose one of your recipes." in response.text
    assert swatch_count() == rows_before


def test_upload_without_a_csrf_token_writes_nothing(demo_client):
    rows_before, files_before = swatch_count(), photo_count()
    response = demo_client.post(
        "/swatches",
        data={"title": "Forged", "recipe_id": "1"},
        files={"photo": ("forged.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 400
    assert swatch_count() == rows_before
    assert photo_count() == files_before


def test_upload_form_asks_for_a_recipe_when_there_are_none(client):
    """A brand-new account has no recipes, so the upload form invites one first."""
    create_user("empty-bench@example.com")
    assert sign_in(client, "empty-bench@example.com", EXTRA_PASSWORD).status_code == 303
    body = client.get("/swatches/new").text
    assert "Create a recipe first" in body
    assert "Add your first dye recipe" in body


def test_archive_grid_renders_seeded_swatches(demo_client):
    body = demo_client.get("/swatches").text
    assert "Madder, fourth simmer" in body
    assert "Brick red" in body
    assert "from" in body  # the source recipe link


def test_archive_sorts_and_filters(demo_client):
    newest = main_pane(demo_client.get("/swatches?sort=newest").text)
    oldest = main_pane(demo_client.get("/swatches?sort=oldest").text)
    assert newest.index("Madder, fourth simmer") < newest.index("Cochineal scarlet")
    assert oldest.index("Cochineal scarlet") < oldest.index("Madder, fourth simmer")

    reds = main_pane(demo_client.get("/swatches?family=Red").text)
    assert "Brick red" in reds
    assert "Warm chestnut" not in reds
    assert demo_client.get("/swatches?family=Nonsense").status_code == 404


def test_swatch_detail_shows_photo_metadata_and_recipe(demo_client):
    body = demo_client.get("/swatches/1").text
    assert "Madder, fourth simmer" in body
    assert "Brick red" in body
    assert "/uploads/" in body
    assert "Madder root on alum wool" in body


def test_edit_swatch_repoints_the_recipe_and_keeps_the_photo(demo_client):
    filename = detail_photo_filename(demo_client.get("/swatches/1").text)

    form = demo_client.get("/swatches/1/edit").text
    response = demo_client.post(
        "/swatches/1/edit",
        data={
            "csrf_token": csrf_token(form),
            "title": "Madder, fifth simmer",
            "colour_name": "Deep rose",
            "colour_family": "Red",
            "dyed_on": "2026-03-20",
            "notes": "Longer bath.",
            "recipe_id": "2",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    detail = demo_client.get("/swatches/1").text
    assert "Madder, fifth simmer" in detail
    assert "Weld yellow on silk habotai" in detail
    assert (UPLOAD_DIR / filename).exists()


def test_edit_swatch_rejects_a_recipe_that_is_not_mine(demo_client, other_user):
    before = demo_client.get("/swatches/1").text
    linked_before = before.split('href="/recipes/', 1)[1].split('"', 1)[0]
    their_recipe = create_recipe(other_user["id"], "Their indigo bath")
    form = demo_client.get("/swatches/1/edit").text
    response = demo_client.post(
        "/swatches/1/edit",
        data={
            "csrf_token": csrf_token(form),
            "title": "Madder, fourth simmer",
            "colour_name": "Brick red",
            "colour_family": "Red",
            "dyed_on": "2026-03-14",
            "notes": "",
            "recipe_id": str(their_recipe),
        },
    )
    assert response.status_code == 200
    assert "Choose one of your recipes." in response.text
    after = demo_client.get("/swatches/1").text
    assert after.split('href="/recipes/', 1)[1].split('"', 1)[0] == linked_before


def test_delete_swatch_removes_the_row_and_the_photo(demo_client):
    created = post_swatch(demo_client, recipe_id=1, title="Temporary swatch")
    swatch_id = int(created.headers["location"].rsplit("/", 1)[1])
    detail = demo_client.get(f"/swatches/{swatch_id}").text
    filename = detail_photo_filename(detail)
    assert (UPLOAD_DIR / filename).exists()

    response = demo_client.post(
        f"/swatches/{swatch_id}/delete",
        data={"csrf_token": csrf_token(detail)},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/swatches"
    assert demo_client.get(f"/swatches/{swatch_id}").status_code == 404
    assert not (UPLOAD_DIR / filename).exists()


def test_delete_without_a_csrf_token_keeps_the_swatch_and_photo(demo_client):
    detail = demo_client.get("/swatches/1").text
    filename = detail_photo_filename(detail)
    response = demo_client.post("/swatches/1/delete", data={}, follow_redirects=False)
    assert response.status_code == 400
    assert demo_client.get("/swatches/1").status_code == 200
    assert (UPLOAD_DIR / filename).exists()


def test_another_accounts_swatch_is_a_404_everywhere(demo_client, other_client, other_user):
    their_recipe = create_recipe(other_user["id"], "Their logwood bath")
    created = post_swatch(other_client, recipe_id=their_recipe, title="Their private swatch")
    swatch_id = int(created.headers["location"].rsplit("/", 1)[1])

    assert other_client.get(f"/swatches/{swatch_id}").status_code == 200
    assert demo_client.get(f"/swatches/{swatch_id}").status_code == 404
    assert demo_client.get(f"/swatches/{swatch_id}/edit").status_code == 404
    edit = demo_client.post(
        f"/swatches/{swatch_id}/edit",
        data={"csrf_token": csrf_token(demo_client.get("/swatches/new").text), "title": "Hijacked"},
        follow_redirects=False,
    )
    assert edit.status_code == 404
    delete = demo_client.post(
        f"/swatches/{swatch_id}/delete",
        data={"csrf_token": csrf_token(demo_client.get("/swatches/new").text)},
        follow_redirects=False,
    )
    assert delete.status_code == 404
    assert other_client.get(f"/swatches/{swatch_id}").status_code == 200
