"""Build public URLs for media_files served via /api/evidence/media."""

from __future__ import annotations

from fastapi import Request

from app.core.config import get_settings


def public_api_base(request: Request) -> str:
    """Return scheme://host[/root] without trailing slash, plus API prefix."""
    settings = get_settings()
    root = str(request.base_url).rstrip("/")
    prefix = settings.api_prefix.rstrip("/") or "/api"
    return f"{root}{prefix}"


def evidence_media_url(request: Request | None, media_ref: str | int | None) -> str | None:
    """
    Convert a media_files ID into a fetchable URL.

    Example: 42 → http://host/api/evidence/media/42
    """
    if media_ref is None or request is None:
        return None

    if isinstance(media_ref, str) and media_ref.lower().startswith(("http://", "https://")):
        return media_ref

    token = str(media_ref).split("?", 1)[0].strip()
    if not token.isdigit():
        return None

    url = f"{public_api_base(request)}/evidence/media/{token}"
    query = str(media_ref).split("?", 1)
    if len(query) == 2 and query[1]:
        return f"{url}?{query[1]}"
    return url
