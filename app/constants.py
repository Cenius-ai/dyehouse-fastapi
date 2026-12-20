"""Canonical vocabularies for the dye workspace.

The plant-source list is the single source of truth reused by the recipe form,
the library filter, the dashboard breakdown and the seed data. Each entry carries
the colour the plant dye typically yields, which drives the swatch dots in the UI.
"""

from __future__ import annotations

from typing import TypedDict


class PlantSource(TypedDict):
    name: str
    slug: str
    colour: str
    family: str


PLANT_SOURCES: list[PlantSource] = [
    {"name": "Madder root", "slug": "madder-root", "colour": "#a8402f", "family": "Red"},
    {"name": "Cochineal", "slug": "cochineal", "colour": "#b3163f", "family": "Red"},
    {"name": "Weld", "slug": "weld", "colour": "#d5c33a", "family": "Yellow"},
    {"name": "Onion skin", "slug": "onion-skin", "colour": "#cf8a3a", "family": "Orange"},
    {"name": "Marigold", "slug": "marigold", "colour": "#e2a72e", "family": "Yellow"},
    {"name": "Woad", "slug": "woad", "colour": "#33578f", "family": "Blue"},
    {"name": "Indigo", "slug": "indigo", "colour": "#2b3f68", "family": "Blue"},
    {"name": "Logwood", "slug": "logwood", "colour": "#4b3457", "family": "Purple"},
    {"name": "Walnut hull", "slug": "walnut-hull", "colour": "#6b4a2c", "family": "Brown"},
    {"name": "Oak gall", "slug": "oak-gall", "colour": "#4f4a3c", "family": "Grey"},
    {"name": "Pomegranate rind", "slug": "pomegranate-rind", "colour": "#b48c3c", "family": "Yellow"},
    {"name": "Osage orange", "slug": "osage-orange", "colour": "#c99a1f", "family": "Yellow"},
]

PLANT_SOURCE_NAMES: tuple[str, ...] = tuple(source["name"] for source in PLANT_SOURCES)
PLANT_SOURCE_BY_NAME = {source["name"]: source for source in PLANT_SOURCES}

FIBRE_TYPES: tuple[str, ...] = (
    "Wool",
    "Silk",
    "Cotton",
    "Linen",
    "Hemp",
    "Alpaca",
    "Cellulose blend",
)

MORDANT_TYPES: tuple[str, ...] = (
    "Alum (potassium aluminium sulfate)",
    "Iron (ferrous sulfate)",
    "Copper (copper sulfate)",
    "Tin (stannous chloride)",
    "Tannin (gallic acid)",
    "Soy milk binder",
    "None - substantive dye",
)

COLOUR_FAMILIES: tuple[str, ...] = (
    "Red",
    "Orange",
    "Yellow",
    "Green",
    "Blue",
    "Purple",
    "Brown",
    "Grey",
    "Black",
)

# Sort keys offered by the list screens.
RECIPE_SORTS: dict[str, str] = {
    "newest": "Newest first",
    "oldest": "Oldest first",
    "name": "Name A–Z",
    "plant": "Plant source A–Z",
}
SWATCH_SORTS: dict[str, str] = {
    "newest": "Newest first",
    "oldest": "Oldest first",
    "title": "Title A–Z",
    "family": "Colour family",
}


def plant_colour(name: str) -> str:
    """Colour a plant source typically yields; neutral grey for anything unknown."""
    source = PLANT_SOURCE_BY_NAME.get(name)
    return source["colour"] if source else "#7c8477"


def plant_slug(name: str) -> str:
    source = PLANT_SOURCE_BY_NAME.get(name)
    return source["slug"] if source else "unknown"


def colour_family_for(name: str) -> str:
    source = PLANT_SOURCE_BY_NAME.get(name)
    return source["family"] if source else "Grey"


def is_valid_plant_source(name: str) -> bool:
    return name in PLANT_SOURCE_BY_NAME
