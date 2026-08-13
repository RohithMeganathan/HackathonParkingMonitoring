"""Dashboard and repeat-offender APIs for the mobile Home screen."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.dashboard import DashboardSummary, RepeatOffender
from app.services.dashboard_service import DashboardService

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardSummary)
def get_dashboard(request: Request, db: Session = Depends(get_db)) -> DashboardSummary:
    """Aggregate today stats, latest activity, and repeat offenders."""
    return DashboardService(db, request).summary()


@router.get("/repeat-offenders", response_model=list[RepeatOffender])
def get_repeat_offenders(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    min_violations: int = Query(default=2, ge=2, le=50, alias="minViolations"),
    days: int = Query(default=1, ge=1, le=90),
    db: Session = Depends(get_db),
) -> list[RepeatOffender]:
    """
    List plates with repeated unauthorized alerts.

    `days=1` scopes to today (dashboard default); raise for longer windows.
    """
    now = datetime.now(timezone.utc)
    since = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    if days > 1:
        from datetime import timedelta

        since = now - timedelta(days=days)
    return DashboardService(db, request).repeat_offenders(
        limit=limit,
        since=since,
        min_violations=min_violations,
    )
