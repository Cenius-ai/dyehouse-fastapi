"""The dashboard overview: counts, newest swatches, breakdown and the empty state."""

from __future__ import annotations

import re

from conftest import EXTRA_PASSWORD, create_user, main_pane, sign_in


def test_dashboard_totals_match_the_seeded_library(demo_client):
    body = demo_client.get("/dashboard").text
    assert "Welcome back, Cenius Field Notes" in body
    assert "8 recipes · 6 swatches" in body
    assert "of fibre recorded across 8 plant sources" in body


def test_dashboard_shows_the_newest_five_swatches(demo_client):
    body = demo_client.get("/dashboard").text
    thumbnails = re.findall(r'class="striperow"[^>]*>', body)
    assert len(thumbnails) == 5, "the rail lists exactly the five newest swatches"
    assert "Madder, fourth simmer" in body


def test_dashboard_breaks_down_plant_sources(demo_client):
    body = demo_client.get("/dashboard").text
    assert "Plant sources in use" in body
    for source in ["Madder root", "Cochineal", "Weld", "Onion skin", "Woad", "Indigo",
                   "Logwood", "Walnut hull"]:
        assert source in body, source
    assert "Colour families" in body


def test_dashboard_quick_actions_point_at_the_create_flows(demo_client):
    body = demo_client.get("/dashboard").text
    assert 'href="/recipes/new"' in body
    assert 'href="/swatches/new"' in body


def test_a_new_account_sees_the_empty_state(client):
    create_user("fresh-shelf@example.com", "Fresh shelf")
    assert sign_in(client, "fresh-shelf@example.com", EXTRA_PASSWORD).status_code == 303

    body = client.get("/dashboard").text
    assert "Your shelf is empty" in body
    assert "Add your first dye recipe" in body
    assert "Upload your first swatch" in body


def test_the_route_index_lists_the_apps_endpoints(client):
    body = client.get("/docs").text
    assert "Every route in this app" in body
    for path in ["/recipes", "/swatches", "/uploads/{filename}", "/dashboard"]:
        assert path in body
    assert client.get("/openapi.json").status_code == 200


def test_recipe_library_and_archive_render_the_seeded_rows(demo_client):
    library = main_pane(demo_client.get("/recipes").text)
    assert library.count("<tr>") >= 9  # the header row plus at least the 8 seeded recipes
    assert "Madder root on alum wool" in library
    assert demo_client.get("/swatches").text.count('class="swatchcard"') >= 6
