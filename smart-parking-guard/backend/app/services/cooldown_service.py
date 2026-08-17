"""Post-resolve grace period so a still-visible vehicle is not re-alerted."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.logging import get_logger
from app.core.runtime_settings import get_runtime_settings
from app.models.alert import Alert
from app.repositories.alert_repository import AlertRepository

logger = get_logger(__name__)


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class CooldownService:
    """
    After a guard resolves an incident, wait DETECTION_COOLDOWN_SECONDS before
    opening a new one for the same plate.

    Open (active / acknowledged) incidents are not time-limited — those are
    reused by AlertService so a parked car cannot spawn a new card every minute.
    """

    def __init__(self, alert_repo: AlertRepository, cooldown_seconds: int | None = None) -> None:
        self.alert_repo = alert_repo
        self._cooldown_override = cooldown_seconds

    @property
    def cooldown_seconds(self) -> int:
        if self._cooldown_override is not None:
            return int(self._cooldown_override)
        return int(get_runtime_settings().get().detection_cooldown_seconds)

    def is_in_cooldown(
        self,
        plate_number: str,
        *,
        now: datetime | None = None,
    ) -> tuple[bool, Alert | None, float]:
        """
        Return (in_cooldown, latest_alert, seconds_remaining).

        Only a recently *resolved* incident blocks a new alert. An open incident
        is reported as in_cooldown so callers never create a second card.
        """
        latest = self.alert_repo.latest_for_plate(plate_number)
        if latest is None:
            return False, None, 0.0

        if latest.alert_status in ("active", "acknowledged"):
            logger.info(
                "Open incident still active plate=%s alert_id=%s status=%s",
                plate_number,
                latest.id,
                latest.alert_status,
            )
            return True, latest, 0.0

        if latest.alert_status != "resolved":
            return False, latest, 0.0

        moment = now or datetime.now(timezone.utc)
        closed_at = latest.resolved_at or latest.created_at
        elapsed = (moment - as_utc(closed_at)).total_seconds()
        remaining = self.cooldown_seconds - elapsed
        if remaining > 0:
            logger.info(
                "Post-resolve cooldown plate=%s remaining=%.1fs last_alert_id=%s",
                plate_number,
                remaining,
                latest.id,
            )
            return True, latest, remaining
        return False, latest, 0.0
