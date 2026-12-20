"""Demo content: one demo dyer, eight recipes and six swatches.

Values are written to be plausible for a working natural dyer (fibre types,
mordant percentages, bath temperatures and timings), with two deliberate edge
cases - a vat dye with no mordant, and an iron-modified purple at 3 percent.
"""

from __future__ import annotations

from typing import TypedDict

# Two demo accounts, each with its own copy of the library below. The first is the
# platform's standard demo identity; the second is the product's own documented demo
# login, printed on the sign-in card.
DEMO_ACCOUNTS: list[dict[str, str]] = [
    {
        "email": "cenius@cenius.ai",
        "username": "cenius",
        "display_name": "Cenius Field Notes",
        "password": "cenius",
        "role": "admin",
    },
    {
        "email": "demo@dyehouse.test",
        "username": "demo",
        "display_name": "Dyehouse Demo",
        "password": "dyehouse123",
        "role": "admin",
    },
]

DEMO_USER: dict[str, str] = DEMO_ACCOUNTS[0]


class RecipeSpec(TypedDict):
    key: str
    name: str
    plant_source: str
    fibre_type: str
    fibre_weight_g: float
    mordant_type: str
    mordant_ratio_pct: float
    dye_method: str
    dye_time_min: int
    temperature_c: int
    notes: str
    age_days: int


RECIPES: list[RecipeSpec] = [
    {
        "key": "madder-wool",
        "name": "Madder root on alum wool",
        "plant_source": "Madder root",
        "fibre_type": "Wool",
        "fibre_weight_g": 250.0,
        "mordant_type": "Alum (potassium aluminium sulfate)",
        "mordant_ratio_pct": 20.0,
        "dye_method": (
            "1. Mordant overnight in 20% alum with a pinch of cream of tartar.\n"
            "2. Simmer 200 g of chopped madder root in a muslin bag for 45 minutes.\n"
            "3. Strain the bath, add the wetted wool and hold at 60 C.\n"
            "4. Lift and air the skein every 15 minutes to let the red oxidise."
        ),
        "dye_time_min": 75,
        "temperature_c": 60,
        "notes": "Hard water pushes madder toward brick; rainwater gives the clearer pink.",
        "age_days": 26,
    },
    {
        "key": "weld-silk",
        "name": "Weld yellow on silk habotai",
        "plant_source": "Weld",
        "fibre_type": "Silk",
        "fibre_weight_g": 120.0,
        "mordant_type": "Alum (potassium aluminium sulfate)",
        "mordant_ratio_pct": 15.0,
        "dye_method": (
            "1. Mordant the silk in 15% alum at 70 C for 45 minutes.\n"
            "2. Simmer 150 g dried weld tops for 40 minutes and strain.\n"
            "3. Enter the silk and hold at 70 C, stirring every 10 minutes.\n"
            "4. Rinse cool and dry in shade."
        ),
        "dye_time_min": 45,
        "temperature_c": 70,
        "notes": "Silk takes weld fast - keep below 80 C to avoid dulling the yellow.",
        "age_days": 21,
    },
    {
        "key": "woad-linen",
        "name": "Woad vat blue on linen",
        "plant_source": "Woad",
        "fibre_type": "Linen",
        "fibre_weight_g": 300.0,
        "mordant_type": "None - substantive dye",
        "mordant_ratio_pct": 0.0,
        "dye_method": (
            "1. Build the vat with 200 g woad powder, soda ash and fructose.\n"
            "2. Hold at 50 C until the vat shows a bronze flower on the surface.\n"
            "3. Dip the pre-wetted linen for 10 minutes, then air for 20.\n"
            "4. Repeat dips for depth, rinse with a drop of vinegar."
        ),
        "dye_time_min": 120,
        "temperature_c": 50,
        "notes": "Vat dye - no mordant. Three dips gives a steady denim shade.",
        "age_days": 18,
    },
    {
        "key": "indigo-cotton",
        "name": "Indigo fructose vat on cotton skeins",
        "plant_source": "Indigo",
        "fibre_type": "Cotton",
        "fibre_weight_g": 400.0,
        "mordant_type": "Tannin (gallic acid)",
        "mordant_ratio_pct": 5.0,
        "dye_method": (
            "1. Scour the cotton, then give a 5% tannin pre-bath and rinse.\n"
            "2. Build the 1-2-3 fructose vat at 50 C and let it reduce for an hour.\n"
            "3. Dip 8 minutes, air 20 minutes, repeat four times.\n"
            "4. Boil off the excess with soap, then dry."
        ),
        "dye_time_min": 150,
        "temperature_c": 50,
        "notes": "Tannin pre-bath lifts the depth on cellulose. Four dips for a mid navy.",
        "age_days": 14,
    },
    {
        "key": "logwood-alpaca",
        "name": "Iron-modifier logwood on alpaca",
        "plant_source": "Logwood",
        "fibre_type": "Alpaca",
        "fibre_weight_g": 180.0,
        "mordant_type": "Iron (ferrous sulfate)",
        "mordant_ratio_pct": 3.0,
        "dye_method": (
            "1. Mordant the alpaca with 3% ferrous sulfate for 30 minutes - no more.\n"
            "2. Simmer 90 g logwood chips for an hour and strain.\n"
            "3. Hold the fibre at 80 C for 45 minutes, keeping the lid on.\n"
            "4. Rinse until the water runs clear; iron after-baths bite fast."
        ),
        "dye_time_min": 90,
        "temperature_c": 80,
        "notes": "Iron is a modifier here: 3% gives aubergine, 5% tips to near-black and brittle fibre.",
        "age_days": 11,
    },
    {
        "key": "walnut-hemp",
        "name": "Walnut hull brown on hemp cloth",
        "plant_source": "Walnut hull",
        "fibre_type": "Hemp",
        "fibre_weight_g": 220.0,
        "mordant_type": "Alum (potassium aluminium sulfate)",
        "mordant_ratio_pct": 10.0,
        "dye_method": (
            "1. Soak 300 g dried walnut hulls for a week, then simmer two hours.\n"
            "2. Mordant the hemp with 10% alum and rinse.\n"
            "3. Simmer the cloth in the strained bath for an hour.\n"
            "4. Dry in the sun for two days to deepen the brown."
        ),
        "dye_time_min": 60,
        "temperature_c": 85,
        "notes": "Tannin-rich and substantive on its own; the alum bath mainly improves lightfastness.",
        "age_days": 9,
    },
    {
        "key": "cochineal-silk",
        "name": "Cochineal scarlet on silk twill",
        "plant_source": "Cochineal",
        "fibre_type": "Silk",
        "fibre_weight_g": 80.0,
        "mordant_type": "Tin (stannous chloride)",
        "mordant_ratio_pct": 6.0,
        "dye_method": (
            "1. Mordant with 6% tin at 60 C, keeping the bath acid with a splash of vinegar.\n"
            "2. Grind 20 g cochineal and simmer for 30 minutes.\n"
            "3. Enter the silk at 60 C and hold for 45 minutes, lifting gently.\n"
            "4. Cool in the bath, then rinse with a little vinegar in the last water."
        ),
        "dye_time_min": 45,
        "temperature_c": 60,
        "notes": "Tin gives the brightest scarlet but brittles silk - weigh the fibre first, every time.",
        "age_days": 6,
    },
    {
        "key": "onion-cotton",
        "name": "Onion skin gold on cotton duck",
        "plant_source": "Onion skin",
        "fibre_type": "Cotton",
        "fibre_weight_g": 350.0,
        "mordant_type": "Alum (potassium aluminium sulfate)",
        "mordant_ratio_pct": 12.0,
        "dye_method": (
            "1. Collect the dry skins from 2 kg of yellow onions and simmer 45 minutes.\n"
            "2. Mordant the cotton with 12% alum, plus 6% soda ash for cellulose.\n"
            "3. Dye at 85 C for an hour, stirring every 15 minutes.\n"
            "4. Soap-rinse at the end to clear the last of the pigment."
        ),
        "dye_time_min": 60,
        "temperature_c": 85,
        "notes": "Cheapest dye in the cupboard. The skins keep for months in a paper bag.",
        "age_days": 3,
    },
]


class SwatchSpec(TypedDict):
    key: str
    title: str
    recipe: str
    colour_name: str
    colour_family: str
    colour: str
    days_ago: int
    notes: str


SWATCHES: list[SwatchSpec] = [
    {
        "key": "madder-4",
        "title": "Madder, fourth simmer",
        "recipe": "madder-wool",
        "colour_name": "Brick red",
        "colour_family": "Red",
        "colour": "#a8402f",
        "days_ago": 2,
        "notes": "Fourth pull from the same bath - the clearest red of the day, no browning.",
    },
    {
        "key": "weld-silk-1",
        "title": "Weld on silk, first bath",
        "recipe": "weld-silk",
        "colour_name": "Clear lemon yellow",
        "colour_family": "Yellow",
        "colour": "#e0cb46",
        "days_ago": 5,
        "notes": "Bright and even. Held at 70 C for exactly 45 minutes.",
    },
    {
        "key": "woad-dip3",
        "title": "Woad vat, third dip",
        "recipe": "woad-linen",
        "colour_name": "Denim blue",
        "colour_family": "Blue",
        "colour": "#3d6099",
        "days_ago": 8,
        "notes": "Three dips, aired 20 minutes between each. Slight striation at the selvedge.",
    },
    {
        "key": "logwood-iron",
        "title": "Logwood with a 3% iron modifier",
        "recipe": "logwood-alpaca",
        "colour_name": "Aubergine",
        "colour_family": "Purple",
        "colour": "#54385f",
        "days_ago": 12,
        "notes": "Deep violet with a grey cast - iron bites quickly, so the bath time was halved.",
    },
    {
        "key": "walnut-hemp-1",
        "title": "Walnut hull on hemp",
        "recipe": "walnut-hemp",
        "colour_name": "Warm chestnut",
        "colour_family": "Brown",
        "colour": "#7a5636",
        "days_ago": 16,
        "notes": "Sun-dried for two days; the brown warmed up noticeably after the first day.",
    },
    {
        "key": "cochineal-scarlet",
        "title": "Cochineal scarlet, tin-mordanted silk",
        "recipe": "cochineal-silk",
        "colour_name": "Scarlet",
        "colour_family": "Red",
        "colour": "#b3163f",
        "days_ago": 22,
        "notes": "Museum-bright. Kept away from direct sun - cochineal fades faster than madder.",
    },
]
