"""Safe authenticated property image upload endpoint with magic-byte validation."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from config import BACKEND_DIR, get_settings
from models import ImageUploadResponse, UserPublic
from services.auth_service import get_current_user

UPLOADS_DIR = BACKEND_DIR / "uploads"
MAX_IMAGE_BYTES = 3 * 1024 * 1024  # 3 MB

router = APIRouter(prefix="/api/uploads", tags=["Uploads"])


def _detect_image_type(data: bytes) -> tuple[str, str] | None:
    """Inspect magic bytes to validate JPEG, PNG, or WEBP image payloads."""
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg", "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png", "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp", "image/webp"
    return None


@router.post("/image", response_model=ImageUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_property_image(
    file: UploadFile = File(...),
    _current_user: UserPublic = Depends(get_current_user),
) -> ImageUploadResponse:
    """Validate and store a JPEG, PNG, or WEBP image (max 3 MB) for authenticated users."""
    raw_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size exceeds the 3 MB limit.",
        )

    detected = _detect_image_type(raw_bytes)
    if detected is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only valid JPEG, PNG, and WEBP images are allowed.",
        )

    ext, mime_type = detected
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    safe_filename = f"{uuid.uuid4().hex}{ext}"
    target_path = Path(UPLOADS_DIR) / safe_filename
    target_path.write_bytes(raw_bytes)

    base_url = get_settings().public_base_url.rstrip("/")
    return ImageUploadResponse(
        url=f"{base_url}/uploads/{safe_filename}",
        filename=safe_filename,
        content_type=mime_type,
        size_bytes=len(raw_bytes),
    )
