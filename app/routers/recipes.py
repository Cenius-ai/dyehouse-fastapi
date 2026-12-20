"""Recipe routes: library, filter, create, detail, edit and delete.

Every query is scoped to the signed-in user, and an id that belongs to somebody
else behaves exactly like an id that does not exist: a 404.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import config
from app.constants import (
    FIBRE_TYPES,
    MORDANT_TYPES,
    PLANT_SOURCE_NAMES,
    RECIPE_SORTS,
)
from app.deps import get_session, require_user, verify_csrf
from app.forms import integer, number, text
from app.models import Recipe, Swatch, User
from app.storage import delete_photo
from app.templating import render, set_flash

logger = logging.getLogger("dyehouse.recipes")

router = APIRouter(prefix="/recipes")

MAX_TEXT = 4000


def _parse_recipe_form(form) -> tuple[dict, dict]:
    """Validate a recipe submission; returns (values, errors)."""
    values = {
        "name": text(form, "name", 160),
        "plant_source": text(form, "plant_source", 80),
        "fibre_type": text(form, "fibre_type", 60),
        "mordant_type": text(form, "mordant_type", 120),
        "dye_method": text(form, "dye_method", MAX_TEXT),
        "notes": text(form, "notes", MAX_TEXT),
    }
    errors: dict[str, str] = {}

    if not values["name"]:
        errors["name"] = "Give the recipe a name you will recognise in the library."
    if values["plant_source"] not in PLANT_SOURCE_NAMES:
        errors["plant_source"] = "Choose a plant source from the list."
    if values["fibre_type"] not in FIBRE_TYPES:
        errors["fibre_type"] = "Choose the fibre you are dyeing."
    if values["mordant_type"] not in MORDANT_TYPES:
        errors["mordant_type"] = "Choose a mordant from the list."

    fibre_weight = number(form, "fibre_weight_g")
    if fibre_weight is None:
        errors["fibre_weight_g"] = "Enter the fibre weight in grams, for example 100."
    elif fibre_weight < 0 or fibre_weight > 100000:
        errors["fibre_weight_g"] = "Enter a fibre weight between 0 and 100000 grams."

    ratio = number(form, "mordant_ratio_pct")
    if ratio is None:
        errors["mordant_ratio_pct"] = "Enter the mordant ratio as a percentage, for example 20."
    elif ratio < 0 or ratio > 100:
        errors["mordant_ratio_pct"] = "The mordant ratio must be between 0 and 100 percent."

    dye_time = integer(form, "dye_time_min")
    if dye_time is None:
        errors["dye_time_min"] = "Enter the dyeing time in minutes."
    elif dye_time < 0 or dye_time > 10000:
        errors["dye_time_min"] = "Enter a dyeing time between 0 and 10000 minutes."

    temperature = integer(form, "temperature_c")
    if temperature is None:
        errors["temperature_c"] = "Enter the bath temperature in degrees Celsius."
    elif temperature < 0 or temperature > 1200:
        errors["temperature_c"] = "Enter a temperature between 0 and 1200 Celsius."

    if not errors:
        values.update(
            fibre_weight_g=fibre_weight,
            mordant_ratio_pct=ratio,
            dye_time_min=dye_time,
            temperature_c=temperature,
        )
    return values, errors


def _my_recipe_or_404(session: Session, user: User, recipe_id: int) -> Recipe:
    recipe = session.scalar(
        select(Recipe).where(Recipe.id == recipe_id, Recipe.user_id == user.id)
    )
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


def _rail(session: Session, user: User) -> list[Recipe]:
    return list(
        session.scalars(
            select(Recipe)
            .where(Recipe.user_id == user.id)
            .order_by(Recipe.created_at.desc(), Recipe.id.desc())
            .limit(config.RAIL_LIMIT)
        )
    )


def _sorted_library(query, sort: str):
    if sort == "oldest":
        return query.order_by(Recipe.created_at.asc(), Recipe.id.asc())
    if sort == "name":
        return query.order_by(Recipe.name.asc())
    if sort == "plant":
        return query.order_by(Recipe.plant_source.asc(), Recipe.name.asc())
    return query.order_by(Recipe.created_at.desc(), Recipe.id.desc())


@router.get("")
async def library(
    request: Request,
    plant_source: str = "",
    sort: str = "newest",
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    if plant_source and plant_source not in PLANT_SOURCE_NAMES:
        raise HTTPException(status_code=404, detail="Unknown plant source filter")
    if sort not in RECIPE_SORTS:
        sort = "newest"

    query = select(Recipe).where(Recipe.user_id == user.id)
    if plant_source:
        query = query.where(Recipe.plant_source == plant_source)
    recipes = list(session.scalars(_sorted_library(query, sort).limit(config.LIST_LIMIT)))
    swatch_counts = dict(
        session.execute(
            select(Swatch.recipe_id, func.count())
            .where(Swatch.user_id == user.id)
            .group_by(Swatch.recipe_id)
        ).all()
    )

    return render(
        request,
        "recipes/list.html",
        user=user,
        recipes=recipes,
        swatch_counts=swatch_counts,
        rail_recipes=_rail(session, user),
        current_id=None,
        plant_filter=plant_source,
        sort=sort,
        total=session.scalar(
            select(func.count()).select_from(Recipe).where(Recipe.user_id == user.id)
        )
        or 0,
    )


@router.get("/new")
async def new_recipe(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    defaults = {
        "name": "",
        "plant_source": "",
        "fibre_type": "Wool",
        "mordant_type": "Alum (potassium aluminium sulfate)",
        "fibre_weight_g": "100",
        "mordant_ratio_pct": "20",
        "dye_time_min": "60",
        "temperature_c": "60",
        "dye_method": "",
        "notes": "",
    }
    return render(
        request,
        "recipes/form.html",
        user=user,
        recipe=None,
        values=defaults,
        errors={},
        rail_recipes=_rail(session, user),
        current_id=None,
    )


@router.post("", dependencies=[Depends(verify_csrf)])
async def create_recipe(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    form = await request.form()
    values, errors = _parse_recipe_form(form)
    if errors:
        return render(
            request,
            "recipes/form.html",
            user=user,
            recipe=None,
            values=values,
            errors=errors,
            rail_recipes=_rail(session, user),
            current_id=None,
        )

    recipe = Recipe(user_id=user.id, **values)
    session.add(recipe)
    session.commit()
    set_flash(request, f"Saved “{recipe.name}” to your library.")
    return RedirectResponse(f"/recipes/{recipe.id}", status_code=303)


@router.get("/{recipe_id}")
async def recipe_detail(
    recipe_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    recipe = _my_recipe_or_404(session, user, recipe_id)
    swatches = list(
        session.scalars(
            select(Swatch)
            .where(Swatch.recipe_id == recipe.id, Swatch.user_id == user.id)
            .order_by(Swatch.created_at.desc(), Swatch.id.desc())
        )
    )
    return render(
        request,
        "recipes/detail.html",
        user=user,
        recipe=recipe,
        swatches=swatches,
        rail_recipes=_rail(session, user),
        current_id=recipe.id,
    )


@router.get("/{recipe_id}/edit")
async def edit_recipe_form(
    recipe_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    recipe = _my_recipe_or_404(session, user, recipe_id)
    values = {
        "name": recipe.name,
        "plant_source": recipe.plant_source,
        "fibre_type": recipe.fibre_type,
        "mordant_type": recipe.mordant_type,
        "fibre_weight_g": f"{recipe.fibre_weight_g:g}",
        "mordant_ratio_pct": f"{recipe.mordant_ratio_pct:g}",
        "dye_time_min": str(recipe.dye_time_min),
        "temperature_c": str(recipe.temperature_c),
        "dye_method": recipe.dye_method,
        "notes": recipe.notes,
    }
    return render(
        request,
        "recipes/form.html",
        user=user,
        recipe=recipe,
        values=values,
        errors={},
        rail_recipes=_rail(session, user),
        current_id=recipe.id,
    )


@router.post("/{recipe_id}/edit", dependencies=[Depends(verify_csrf)])
async def edit_recipe(
    recipe_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    recipe = _my_recipe_or_404(session, user, recipe_id)
    form = await request.form()
    values, errors = _parse_recipe_form(form)
    if errors:
        return render(
            request,
            "recipes/form.html",
            user=user,
            recipe=recipe,
            values=values,
            errors=errors,
            rail_recipes=_rail(session, user),
            current_id=recipe.id,
        )

    for field, value in values.items():
        setattr(recipe, field, value)
    session.commit()
    set_flash(request, f"Updated “{recipe.name}”.")
    return RedirectResponse(f"/recipes/{recipe.id}", status_code=303)


@router.post("/{recipe_id}/delete", dependencies=[Depends(verify_csrf)])
async def delete_recipe(
    recipe_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    recipe = _my_recipe_or_404(session, user, recipe_id)
    name = recipe.name
    filenames = [swatch.image_filename for swatch in recipe.swatches]
    session.delete(recipe)
    session.commit()
    for filename in filenames:
        delete_photo(filename)
    logger.info("deleted recipe %s with %d swatch photo(s)", recipe_id, len(filenames))
    set_flash(request, f"Deleted “{name}” and its {len(filenames)} swatch(es).", "warn")
    return RedirectResponse("/recipes", status_code=303)
