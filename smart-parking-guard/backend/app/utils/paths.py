"""Path helpers for camera / demo assets."""

from pathlib import Path

from app.core.config import BACKEND_DIR


def resolve_project_path(path: str) -> Path:
    """Resolve a path relative to the backend directory when not absolute."""
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return (BACKEND_DIR / candidate).resolve()
