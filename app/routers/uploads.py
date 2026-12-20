"""Photo serving: uploads/ is never mounted statically.

A photo is returned only to the account that owns its swatch row. Unknown names,
path traversal attempts and other people's files all get the same 404.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_session, require_user
from app.models import Swatch, User
from app.storage import photo_path

router = APIRouter()

NOT_FOUND = HTTPException(status_code=404, detail="Photo not found")


@router.get("/uploads/{filename}")
async def serve_photo(
    filename: str,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    swatch = session.scalar(
        select(Swatch).where(
            Swatch.image_filename == filename,
            Swatch.user_id == user.id,
        )
    )
    if swatch is None:
        raise NOT_FOUND
    path = photo_path(swatch.image_filename)
    if path is None:
        raise NOT_FOUND

    no_store = request.query_params.get("v") is not None
    headers = {
        "Content-Disposition": f'inline; filename="{swatch.image_filename}"',
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store" if no_store else "private, max-age=300",
    }
    return FileResponse(path, media_type=swatch.image_content_type, headers=headers)
