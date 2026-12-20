"""Photo validation, storage and traversal-safe path resolution.

Nothing reaches the disk until the upload has been checked: the declared type or
extension must be PNG/JPEG, the size must be within the cap, and the first bytes
must actually be a PNG or JPEG signature. Stored files are named by UUID inside
uploads/, which is never statically mounted - photos are served by an
owner-checked route only.
"""

from __future__ import annotations

import logging
import re
import uuid
from pathlib import Path

from starlette.datastructures import UploadFile

from app import config
from app.exceptions import UploadRejected

logger = logging.getLogger("dyehouse.storage")

STORED_NAME_RE = re.compile(r"^[0-9a-f]{32}\.(?:png|jpg)$")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"

UNSUPPORTED_MESSAGE = "Images must be a PNG or JPEG under 5 MB."


def ensure_upload_dir() -> Path:
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return config.UPLOAD_DIR


def sniff_image_type(head: bytes) -> str | None:
    """Return the real type of the bytes, ignoring whatever the client claimed."""
    if head.startswith(PNG_SIGNATURE):
        return "image/png"
    if head.startswith(JPEG_SIGNATURE):
        return "image/jpeg"
    return None


def _declared_type_is_acceptable(upload: UploadFile) -> bool:
    declared = (upload.content_type or "").lower().split(";")[0].strip()
    suffix = Path(upload.filename or "").suffix.lower()
    return declared in config.ALLOWED_IMAGE_TYPES or suffix in config.ALLOWED_IMAGE_EXTENSIONS


async def read_validated_photo(upload: UploadFile | None) -> tuple[bytes, str]:
    """Validate an upload and return (bytes, content_type). Raises UploadRejected."""
    if upload is None or not getattr(upload, "filename", ""):
        raise UploadRejected("Choose a photo to upload.")
    if not _declared_type_is_acceptable(upload):
        raise UploadRejected(UNSUPPORTED_MESSAGE)

    data = await upload.read(config.MAX_UPLOAD_BYTES + 1)
    if not data:
        raise UploadRejected("That file is empty - choose a PNG or JPEG photo.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise UploadRejected(UNSUPPORTED_MESSAGE)

    content_type = sniff_image_type(data[:16])
    if content_type is None:
        raise UploadRejected(UNSUPPORTED_MESSAGE)
    return data, content_type


def write_photo(data: bytes, content_type: str) -> str:
    """Write validated bytes under a UUID filename and return that filename."""
    extension = ".png" if content_type == "image/png" else ".jpg"
    filename = f"{uuid.uuid4().hex}{extension}"
    target = ensure_upload_dir() / filename
    target.write_bytes(data)
    logger.info("stored photo %s (%d bytes, %s)", filename, len(data), content_type)
    return filename


def photo_path(filename: str) -> Path | None:
    """Resolve a stored filename inside uploads/, or None if it escapes the dir."""
    if not filename or not STORED_NAME_RE.match(filename):
        return None
    base = ensure_upload_dir().resolve()
    candidate = (base / filename).resolve()
    if candidate.parent != base or not candidate.is_file():
        return None
    return candidate


def delete_photo(filename: str) -> bool:
    """Remove a stored photo; a name outside uploads/ is ignored, never deleted."""
    path = photo_path(filename)
    if path is None:
        return False
    try:
        path.unlink()
    except OSError:
        logger.warning("could not remove photo %s", filename, exc_info=True)
        return False
    return True
