"""Idempotent demo content: the standard demo account, eight recipes and six swatches.

`python -m app.seed` seeds and exits - it never starts the HTTP server. The same
function runs on the app's normal boot path, so a bare `uvicorn` start on a fresh
clone lands on a fully populated library.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.constants import plant_colour
from app.data.seed_content import DEMO_ACCOUNTS, RECIPES, SWATCHES
from app.db import init_db, session_scope
from app.imaging import weave_png
from app.models import Recipe, Swatch, User
from app.security import hash_password
from app.storage import ensure_upload_dir, photo_path, write_photo

logger = logging.getLogger("dyehouse.seed")


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def _create_demo_library(session: Session, account: dict[str, str]) -> dict[str, int]:
    """Create one demo account and its copy of the demo library."""
    now = _now()
    user = User(
        email=account["email"],
        username=account["username"],
        display_name=account["display_name"],
        password_hash=hash_password(account["password"]),
        role=account["role"],
        created_at=now - timedelta(days=40),
    )
    session.add(user)
    session.flush()  # generated key is needed by every child row

    recipe_ids: dict[str, int] = {}
    for spec in RECIPES:
        created_at = now - timedelta(days=spec["age_days"])
        recipe = Recipe(
            user_id=user.id,
            name=spec["name"],
            plant_source=spec["plant_source"],
            fibre_type=spec["fibre_type"],
            fibre_weight_g=spec["fibre_weight_g"],
            mordant_type=spec["mordant_type"],
            mordant_ratio_pct=spec["mordant_ratio_pct"],
            dye_method=spec["dye_method"],
            dye_time_min=spec["dye_time_min"],
            temperature_c=spec["temperature_c"],
            notes=spec["notes"],
            created_at=created_at,
            updated_at=created_at,
        )
        session.add(recipe)
        session.flush()
        recipe_ids[spec["key"]] = recipe.id

    for spec in SWATCHES:
        recipe_id = recipe_ids[spec["recipe"]]
        photo = weave_png(spec["colour"])
        filename = write_photo(photo, "image/png")
        dyed_on = (now - timedelta(days=spec["days_ago"])).date()
        session.add(
            Swatch(
                user_id=user.id,
                recipe_id=recipe_id,
                title=spec["title"],
                colour_name=spec["colour_name"],
                colour_family=spec["colour_family"],
                dyed_on=dyed_on,
                notes=spec["notes"],
                image_filename=filename,
                image_content_type="image/png",
                image_bytes=len(photo),
                created_at=now - timedelta(days=spec["days_ago"]),
            )
        )

    logger.info(
        "seeded the demo library for %s: %d recipes, %d swatches",
        account["email"],
        len(RECIPES),
        len(SWATCHES),
    )
    return {"users": 1, "recipes": len(RECIPES), "swatches": len(SWATCHES)}


def _repair_missing_photos(session: Session) -> int:
    """Re-draw any swatch photo whose file disappeared (uploads/ wiped, say)."""
    repaired = 0
    for swatch in session.scalars(select(Swatch)):
        if photo_path(swatch.image_filename) is not None:
            continue
        colour = plant_colour(swatch.recipe.plant_source) if swatch.recipe else "#7c8477"
        photo = weave_png(colour)
        swatch.image_filename = write_photo(photo, "image/png")
        swatch.image_content_type = "image/png"
        swatch.image_bytes = len(photo)
        repaired += 1
    if repaired:
        logger.info("regenerated %d missing swatch photo(s)", repaired)
    return repaired


def seed_if_empty() -> dict[str, int] | None:
    """Seed the demo library when the database has no users.

    Returns the created counts, or None when content was already present.
    """
    init_db()
    ensure_upload_dir()
    with session_scope() as session:
        if session.scalar(select(func.count()).select_from(User)):
            _repair_missing_photos(session)
            return None
        totals = {"users": 0, "recipes": 0, "swatches": 0}
        for account in DEMO_ACCOUNTS:
            created = _create_demo_library(session, account)
            for key, value in created.items():
                totals[key] += value
        return totals


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    counts = seed_if_empty()
    if counts is None:
        print("Already seeded - nothing to do")
    else:
        users = counts["users"]
        print(
            f"Seeded {users} user{'' if users == 1 else 's'}, "
            f"{counts['recipes']} recipes, {counts['swatches']} swatches"
        )
    return 0


if __name__ == "__main__":  # pragma: no cover - script entry point
    raise SystemExit(main())
