from pathlib import Path
from uuid import uuid4

from app.config import settings


def path_for(key: str) -> Path:
    return settings.upload_dir / key


def save_bytes(data: bytes, suffix: str) -> str:
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    key = f"{uuid4().hex}{suffix}"
    path_for(key).write_bytes(data)
    return key


def delete(key: str | None):
    if key:
        path_for(key).unlink(missing_ok=True)
