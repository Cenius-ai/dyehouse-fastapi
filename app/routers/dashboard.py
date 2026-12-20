"""Dashboard: counts, newest swatch thumbnails and the plant-source breakdown."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import config
from app.constants import PLANT_SOURCES
from app.deps import get_session, require_user
from app.models import Recipe, Swatch, User
from app.templating import render

router = APIRouter()


@router.get("/dashboard")
async def dashboard(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    return dashboard_page(request, user, session)


def dashboard_page(request: Request, user: User, session: Session) -> HTMLResponse:
    """The signed-in overview, rendered for /dashboard and for / when signed in."""
    recipe_count = session.scalar(
        select(func.count()).select_from(Recipe).where(Recipe.user_id == user.id)
    ) or 0
    swatch_count = session.scalar(
        select(func.count()).select_from(Swatch).where(Swatch.user_id == user.id)
    ) or 0
    fibre_total = session.scalar(
        select(func.coalesce(func.sum(Recipe.fibre_weight_g), 0.0)).where(Recipe.user_id == user.id)
    ) or 0.0

    newest_swatches = session.scalars(
        select(Swatch)
        .where(Swatch.user_id == user.id)
        .order_by(Swatch.created_at.desc(), Swatch.id.desc())
        .limit(5)
    ).all()
    recent_recipes = session.scalars(
        select(Recipe)
        .where(Recipe.user_id == user.id)
        .order_by(Recipe.created_at.desc(), Recipe.id.desc())
        .limit(5)
    ).all()
    rail_recipes = session.scalars(
        select(Recipe)
        .where(Recipe.user_id == user.id)
        .order_by(Recipe.created_at.desc(), Recipe.id.desc())
        .limit(config.RAIL_LIMIT)
    ).all()

    plant_counts = dict(
        session.execute(
            select(Recipe.plant_source, func.count())
            .where(Recipe.user_id == user.id)
            .group_by(Recipe.plant_source)
        ).all()
    )
    breakdown = sorted(
        (
            {
                "name": source["name"],
                "slug": source["slug"],
                "colour": source["colour"],
                "family": source["family"],
                "count": plant_counts[source["name"]],
            }
            for source in PLANT_SOURCES
            if plant_counts.get(source["name"])
        ),
        key=lambda row: (-row["count"], row["name"]),
    )

    family_rows = session.execute(
        select(Swatch.colour_family, func.count())
        .where(Swatch.user_id == user.id, Swatch.colour_family != "")
        .group_by(Swatch.colour_family)
    ).all()
    family_total = sum(count for _, count in family_rows) or 1
    colour_mix = sorted(
        (
            {
                "name": family,
                "count": count,
                "share": round(count * 100 / family_total),
            }
            for family, count in family_rows
        ),
        key=lambda row: (-row["count"], row["name"]),
    )

    return render(
        request,
        "dashboard.html",
        user=user,
        counts={"recipes": recipe_count, "swatches": swatch_count},
        fibre_total=fibre_total,
        newest_swatches=newest_swatches,
        recent_recipes=recent_recipes,
        rail_recipes=rail_recipes,
        breakdown=breakdown,
        colour_mix=colour_mix,
        plant_source_count=len(plant_counts),
    )
