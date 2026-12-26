"""Uploaded files: type and size limits, random names, checksum."""

import hashlib
import secrets
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.core.config import settings

TYPES = {".pdf": b"%PDF", ".png": b"\x89PNG", ".jpg": b"\xff\xd8", ".jpeg": b"\xff\xd8", ".docx": b"PK"}


def root() -> Path:
    path = Path(settings.upload_dir).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def store(upload: UploadFile) -> tuple[str, str, str]:
    """Save an upload; returns (storage key, original name, sha256)."""
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in TYPES:
        raise HTTPException(422, "Upload a PDF, PNG, JPG or DOCX file")
    data = upload.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"Files are limited to {settings.max_upload_mb} MB")
    if not data.startswith(TYPES[suffix]):
        raise HTTPException(422, "The file content does not match its extension")
    key = secrets.token_hex(24) + suffix
    (root() / key).write_bytes(data)
    return key, Path(upload.filename).name[:255], hashlib.sha256(data).hexdigest()


def path_for(key: str) -> Path:
    path = (root() / Path(key).name).resolve()
    if not path.is_file():
        raise HTTPException(404, "File not found")
    return path
