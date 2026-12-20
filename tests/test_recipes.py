"""Recipe CRUD: create, read, filter, edit, delete and ownership scoping."""

from __future__ import annotations

from conftest import UPLOAD_DIR, csrf_token, create_recipe, detail_photo_filename, main_pane, png_bytes

RECIPE_FORM = {
    "name": "Weld on linen, second run",
    "plant_source": "Weld",
    "fibre_type": "Linen",
    "fibre_weight_g": "150",
    "mordant_type": "Alum (potassium aluminium sulfate)",
    "mordant_ratio_pct": "18",
    "dye_time_min": "55",
    "temperature_c": "75",
    "dye_method": "1. Mordant.\n2. Dye at 75 C.",
    "notes": "Clear yellow, no dulling.",
}


def post_recipe(client, **overrides):
    data = dict(RECIPE_FORM)
    data.update(overrides)
    data["csrf_token"] = csrf_token(client.get("/recipes/new").text)
    return client.post("/recipes", data=data, follow_redirects=False)


def test_create_recipe_redirects_to_its_detail_page(demo_client):
    response = post_recipe(demo_client)
    assert response.status_code == 303
    location = response.headers["location"]
    assert location.startswith("/recipes/")

    detail = demo_client.get(location)
    assert detail.status_code == 200
    assert "Weld on linen, second run" in detail.text
    assert "18.0% of fibre weight" in detail.text

    library = demo_client.get("/recipes").text
    assert "Weld on linen, second run" in library


def test_create_recipe_rejects_a_blank_name_and_bad_numbers(demo_client):
    marker = "Nothing-in-particular bath"
    response = post_recipe(
        demo_client, name="", fibre_weight_g="heavy", mordant_ratio_pct="", notes=marker
    )
    assert response.status_code == 200
    assert "Give the recipe a name you will recognise in the library." in response.text
    assert "Enter the fibre weight in grams" in response.text
    assert "Enter the mordant ratio as a percentage" in response.text
    assert marker not in demo_client.get("/recipes").text


def test_create_recipe_rejects_a_plant_source_outside_the_vocabulary(demo_client):
    response = post_recipe(demo_client, name="Bogus plant", plant_source="Mystery berry")
    assert response.status_code == 200
    assert "Choose a plant source from the list." in response.text


def test_library_lists_the_seeded_recipes_and_filters_by_plant_source(demo_client):
    library = main_pane(demo_client.get("/recipes").text)
    assert "Madder root on alum wool" in library
    assert "Onion skin gold on cotton duck" in library
    assert "Madder root" in library and "Weld" in library

    filtered = main_pane(demo_client.get("/recipes?plant_source=Weld").text)
    assert "Weld yellow on silk habotai" in filtered
    assert "Madder root on alum wool" not in filtered
    assert 'value="Weld" selected' in filtered


def test_library_reports_an_empty_filter_without_erroring(demo_client):
    response = demo_client.get("/recipes?plant_source=Osage orange")
    assert response.status_code == 200
    assert "No recipes for that plant source" in response.text
    assert "Clear filter" in response.text


def test_unknown_filter_values_are_a_404(demo_client):
    assert demo_client.get("/recipes?plant_source=Unobtainium").status_code == 404


def test_detail_page_shows_every_recorded_field(demo_client):
    body = demo_client.get("/recipes/1").text
    for expected in ["Madder root", "Wool", "Alum (potassium aluminium sulfate)",
                     "Mordant calculator", "Dye method", "Notes"]:
        assert expected in body
    assert 'data-mordant-ratio="20.0"' in body


def test_recipe_without_swatches_links_to_the_upload_form(other_client, other_user):
    recipe_id = create_recipe(other_user["id"], "Lone madder bath")
    body = other_client.get(f"/recipes/{recipe_id}").text
    assert "No swatches from this recipe yet." in body
    assert f"/swatches/new?recipe_id={recipe_id}" in body


def test_edit_prefills_every_field_and_saves(demo_client):
    created = post_recipe(demo_client, name="Editable weld bath")
    recipe_id = int(created.headers["location"].rsplit("/", 1)[1])

    form = demo_client.get(f"/recipes/{recipe_id}/edit").text
    assert 'value="Editable weld bath"' in form
    assert 'value="150"' in form   # stored fibre weight
    assert 'value="18"' in form    # stored mordant ratio
    assert 'value="Linen"' in form or 'value="Linen" selected' in form
    assert "1. Mordant." in form

    response = demo_client.post(
        f"/recipes/{recipe_id}/edit",
        data={**RECIPE_FORM, "name": "Editable weld bath", "csrf_token": csrf_token(form),
              "mordant_ratio_pct": "25", "notes": "Second run, hotter bath."},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == f"/recipes/{recipe_id}"

    detail = demo_client.get(f"/recipes/{recipe_id}").text
    assert "25.0% of fibre weight" in detail
    assert 'data-mordant-ratio="25.0"' in detail
    assert "Second run, hotter bath." in detail


def test_delete_removes_the_recipe_and_its_swatches(demo_client):
    created = post_recipe(demo_client, name="Doomed recipe")
    recipe_id = int(created.headers["location"].rsplit("/", 1)[1])

    detail = demo_client.get(f"/recipes/{recipe_id}").text
    response = demo_client.post(
        f"/recipes/{recipe_id}/delete",
        data={"csrf_token": csrf_token(detail)},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/recipes"
    assert demo_client.get(f"/recipes/{recipe_id}").status_code == 404
    assert "Doomed recipe" not in demo_client.get("/recipes").text


def test_deleting_a_recipe_also_removes_its_swatches_and_photos(demo_client):
    created = post_recipe(demo_client, name="Recipe with a swatch")
    recipe_id = int(created.headers["location"].rsplit("/", 1)[1])

    page = demo_client.get("/swatches/new").text
    upload = demo_client.post(
        "/swatches",
        data={
            "csrf_token": csrf_token(page),
            "title": "Swatch of doom",
            "colour_name": "Mud",
            "colour_family": "Brown",
            "dyed_on": "2026-03-01",
            "notes": "",
            "recipe_id": str(recipe_id),
        },
        files={"photo": ("doom.png", png_bytes("#6b4a2c"), "image/png")},
        follow_redirects=False,
    )
    assert upload.status_code == 303
    swatch_id = int(upload.headers["location"].rsplit("/", 1)[1])
    filename = detail_photo_filename(demo_client.get(f"/swatches/{swatch_id}").text)
    assert (UPLOAD_DIR / filename).exists()

    detail = demo_client.get(f"/recipes/{recipe_id}").text
    response = demo_client.post(
        f"/recipes/{recipe_id}/delete",
        data={"csrf_token": csrf_token(detail)},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert demo_client.get(f"/recipes/{recipe_id}").status_code == 404
    assert demo_client.get(f"/swatches/{swatch_id}").status_code == 404
    assert not (UPLOAD_DIR / filename).exists(), "the swatch photo is removed with its recipe"


def test_delete_without_a_csrf_token_keeps_the_recipe(demo_client):
    response = demo_client.post("/recipes/1/delete", data={}, follow_redirects=False)
    assert response.status_code == 400
    assert demo_client.get("/recipes/1").status_code == 200


def test_another_accounts_recipe_is_a_404_everywhere(demo_client, other_client, other_user):
    their_recipe = create_recipe(other_user["id"], "Their private madder bath")

    assert other_client.get(f"/recipes/{their_recipe}").status_code == 200
    assert demo_client.get(f"/recipes/{their_recipe}").status_code == 404
    assert demo_client.get(f"/recipes/{their_recipe}/edit").status_code == 404

    # ...including attempts to write to it
    edit = demo_client.post(
        f"/recipes/{their_recipe}/edit",
        data={**RECIPE_FORM, "csrf_token": csrf_token(demo_client.get("/recipes/new").text)},
        follow_redirects=False,
    )
    assert edit.status_code == 404
    delete = demo_client.post(
        f"/recipes/{their_recipe}/delete",
        data={"csrf_token": csrf_token(demo_client.get("/recipes/new").text)},
        follow_redirects=False,
    )
    assert delete.status_code == 404
    assert other_client.get(f"/recipes/{their_recipe}").status_code == 200
