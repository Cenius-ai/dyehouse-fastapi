"""Swatch routes: archive grid, upload, detail, edit and delete.

Photos are validated before anything is written, and the linked recipe is
re-validated as belonging to the signed-in user on every write so a posted
recipe_id can never attach a swatch to somebody else's recipe.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import config
from app.constants import COLOUR_FAMILIES, SWATCH_SORTS
from app.deps import get_session, require_user, verify_csrf
from app.exceptions import UploadRejected
from app.forms import day, integer, text
from app.models import Recipe, Swatch, User
from app.storage import delete_photo, read_validated_photo, write_photo
from app.templating import render, set_flash

logger = logging.getLogger("dyehouse.swatches")

router = APIRouter(prefix="/swatches")

MAX_TEXT = 4000
CHOOSE_RECIPE = "Choose one of your recipes."


def _my_recipe(session: Session, user: User, recipe_id: int | None) -> Recipe | None:
    if not recipe_id:
        return None
    return session.scalar(select(Recipe).where(Recipe.id == recipe_id, Recipe.user_id == user.id))


def _my_swatch_or_404(session: Session, user: User, swatch_id: int) -> Swatch:
    swatch = session.scalar(
        select(Swatch).where(Swatch.id == swatch_id, Swatch.user_id == user.id)
    )
    if swatch is None:
        raise HTTPException(status_code=404, detail="Swatch not found")
    return swatch


def _rail(session: Session, user: User) -> list[Swatch]:
    return list(
        session.scalars(
            select(Swatch)
            .where(Swatch.user_id == user.id)
            .order_by(Swatch.created_at.desc(), Swatch.id.desc())
            .limit(config.RAIL_LIMIT)
        )
    )


def _my_recipes(session: Session, user: User) -> list[Recipe]:
    return list(
        session.scalars(
            select(Recipe).where(Recipe.user_id == user.id).order_by(Recipe.name.asc())
        )
    )


def _parse_text_fields(form, session: Session, user: User) -> tuple[dict, dict]:
    values = {
        "title": text(form, "title", 160),
        "colour_name": text(form, "colour_name", 120),
        "colour_family": text(form, "colour_family", 40),
        "notes": text(form, "notes", MAX_TEXT),
        "dyed_on": text(form, "dyed_on", 10),
    }
    errors: dict[str, str] = {}
    if not values["title"]:
        errors["title"] = "Give the swatch a title, for example “Madder, fourth simmer”."
    if values["colour_family"] and values["colour_family"] not in COLOUR_FAMILIES:
        errors["colour_family"] = "Choose a colour family from the list."
    if values["dyed_on"] and day(form, "dyed_on") is None:
        errors["dyed_on"] = "Enter the date dyed as YYYY-MM-DD."

    recipe = _my_recipe(session, user, integer(form, "recipe_id"))
    if recipe is None:
        errors["recipe_id"] = CHOOSE_RECIPE
    return values, errors, recipe


def _sorted_archive(query, sort: str):
    if sort == "oldest":
        return query.order_by(Swatch.created_at.asc(), Swatch.id.asc())
    if sort == "title":
        return query.order_by(Swatch.title.asc())
    if sort == "family":
        return query.order_by(Swatch.colour_family.asc(), Swatch.created_at.desc())
    return query.order_by(Swatch.created_at.desc(), Swatch.id.desc())


@router.get("")
async def archive(
    request: Request,
    family: str = "",
    sort: str = "newest",
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    if family and family not in COLOUR_FAMILIES:
        raise HTTPException(status_code=404, detail="Unknown colour family filter")
    if sort not in SWATCH_SORTS:
        sort = "newest"

    query = select(Swatch).where(Swatch.user_id == user.id)
    if family:
        query = query.where(Swatch.colour_family == family)
    swatches = list(session.scalars(_sorted_archive(query, sort).limit(config.LIST_LIMIT)))

    return render(
        request,
        "swatches/list.html",
        user=user,
        swatches=swatches,
        rail_swatches=_rail(session, user),
        family_filter=family,
        sort=sort,
        total=session.scalar(
            select(func.count()).select_from(Swatch).where(Swatch.user_id == user.id)
        )
        or 0,
        recipe_count=session.scalar(
            select(func.count()).select_from(Recipe).where(Recipe.user_id == user.id)
        )
        or 0,
    )


@router.get("/new")
async def new_swatch(
    request: Request,
    recipe_id: int = 0,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    recipes = _my_recipes(session, user)
    preselected = _my_recipe(session, user, recipe_id)
    values = {"title": "", "colour_name": "", "colour_family": "", "notes": "", "dyed_on": ""}
    return render(
        request,
        "swatches/form.html",
        user=user,
        swatch=None,
        recipes=recipes,
        values=values,
        errors={},
        selected_recipe_id=preselected.id if preselected else 0,
        rail_swatches=_rail(session, user),
        current_id=None,
    )


@router.post("", dependencies=[Depends(verify_csrf)])
async def create_swatch(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    form = await request.form()
    values, errors, recipe = _parse_text_fields(form, session, user)

    photo = form.get("photo")
    photo_bytes = None
    content_type = ""
    if isinstance(photo, str) or photo is None or not getattr(photo, "filename", ""):
        errors["photo"] = "Choose a PNG or JPEG photo of the dyed cloth."
    else:
        try:
            photo_bytes, content_type = await read_validated_photo(photo)
        except UploadRejected as rejected:
            errors["photo"] = rejected.message

    if errors:
        return render(
            request,
            "swatches/form.html",
            user=user,
            swatch=None,
            recipes=_my_recipes(session, user),
            values=values,
            errors=errors,
            selected_recipe_id=0,
            rail_swatches=_rail(session, user),
            current_id=None,
        )

    filename = write_photo(photo_bytes, content_type)
    swatch = Swatch(
        user_id=user.id,
        recipe_id=recipe.id,
        title=values["title"],
        colour_name=values["colour_name"],
        colour_family=values["colour_family"],
        dyed_on=day(form, "dyed_on"),
        notes=values["notes"],
        image_filename=filename,
        image_content_type=content_type,
        image_bytes=len(photo_bytes),
    )
    session.add(swatch)
    session.commit()
    set_flash(request, f"Filed “{swatch.title}” in your colour archive.")
    return RedirectResponse(f"/swatches/{swatch.id}", status_code=303)


@router.get("/{swatch_id}")
async def swatch_detail(
    swatch_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    swatch = _my_swatch_or_404(session, user, swatch_id)
    return render(
        request,
        "swatches/detail.html",
        user=user,
        swatch=swatch,
        rail_swatches=_rail(session, user),
        current_id=swatch.id,
    )


@router.get("/{swatch_id}/edit")
async def edit_swatch_form(
    swatch_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    swatch = _my_swatch_or_404(session, user, swatch_id)
    values = {
        "title": swatch.title,
        "colour_name": swatch.colour_name,
        "colour_family": swatch.colour_family,
        "notes": swatch.notes,
        "dyed_on": swatch.dyed_on.isoformat() if swatch.dyed_on else "",
    }
    return render(
        request,
        "swatches/form.html",
        user=user,
        swatch=swatch,
        recipes=_my_recipes(session, user),
        values=values,
        errors={},
        rail_swatches=_rail(session, user),
        current_id=swatch.id,
    )


@router.post("/{swatch_id}/edit", dependencies=[Depends(verify_csrf)])
async def edit_swatch(
    swatch_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    swatch = _my_swatch_or_404(session, user, swatch_id)
    form = await request.form()
    values, errors, recipe = _parse_text_fields(form, session, user)

    photo = form.get("photo")
    replacement: tuple[bytes, str] | None = None
    if photo is not None and not isinstance(photo, str) and getattr(photo, "filename", ""):
        try:
            replacement = await read_validated_photo(photo)
        except UploadRejected as rejected:
            errors["photo"] = rejected.message

    if errors:
        return render(
            request,
            "swatches/form.html",
            user=user,
            swatch=swatch,
            recipes=_my_recipes(session, user),
            values=values,
            errors=errors,
            rail_swatches=_rail(session, user),
            current_id=swatch.id,
        )

    previous_filename = swatch.image_filename
    if replacement is not None:
        data, content_type = replacement
        swatch.image_filename = write_photo(data, content_type)
        swatch.image_content_type = content_type
        swatch.image_bytes = len(data)

    swatch.recipe_id = recipe.id
    swatch.title = values["title"]
    swatch.colour_name = values["colour_name"]
    swatch.colour_family = values["colour_family"]
    swatch.dyed_on = day(form, "dyed_on")
    swatch.notes = values["notes"]
    session.commit()

    if replacement is not None:
        delete_photo(previous_filename)

    set_flash(request, f"Updated “{swatch.title}”.")
    return RedirectResponse(f"/swatches/{swatch.id}", status_code=303)


@router.post("/{swatch_id}/delete", dependencies=[Depends(verify_csrf)])
async def delete_swatch(
    swatch_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    swatch = _my_swatch_or_404(session, user, swatch_id)
    title = swatch.title
    filename = swatch.image_filename
    session.delete(swatch)
    session.commit()
    delete_photo(filename)
    logger.info("deleted swatch %s and photo %s", swatch_id, filename)
    set_flash(request, f"Deleted “{title}” and its photo.", "warn")
    return RedirectResponse("/swatches", status_code=303)
