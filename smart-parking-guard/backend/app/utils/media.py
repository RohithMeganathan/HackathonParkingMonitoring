"""Build public URLs for evidence files served under /api/evidence/media."""

from __future__ import annotations

from pathlib import Path

from fastapi import Request

from app.core.config import get_settings
from app.services.evidence_service import EvidenceService


def public_api_base(request: Request) -> str:
    """Return scheme://host[/root] without trailing slash, plus API prefix."""
    settings = get_settings()
    root = str(request.base_url).rstrip("/")
    prefix = settings.api_prefix.rstrip("/") or "/api"
    return f"{root}{prefix}"


def evidence_media_url(request: Request | None, stored_path: str | None) -> str | None:
    """
    Convert a DB-stored evidence path into a fetchable URL.

    Example: 2026/08/12/frame.jpg → http://host/api/evidence/media/2026/08/12/frame.jpg
    """
    if not stored_path or request is None:
        return None

    evidence = EvidenceService()
    path = Path(stored_path)
    if path.is_absolute():
        try:
            relative = path.resolve().relative_to(evidence.storage_root.resolve())
        except ValueError:
            return None
    else:
        relative = Path(stored_path.replace("\\", "/"))

    posix = relative.as_posix().lstrip("/")
    if not posix or ".." in posix.split("/"):
        return None
    return f"{public_api_base(request)}/evidence/media/{posix}"
