"""Duplicate-alert cooldown helpers."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.runtime_settings import get_runtime_settings
from app.models.alert import Alert
from app.repositories.alert_repository import AlertRepository

logger = get_logger(__name__)


class CooldownService:
    """Prevent alert spam for the same plate within DETECTION_COOLDOWN_SECONDS."""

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
        """
        latest = self.alert_repo.latest_for_plate(plate_number)
        if latest is None:
            return False, None, 0.0

        moment = now or datetime.now(timezone.utc)
        created = latest.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        elapsed = (moment - created).total_seconds()
        remaining = self.cooldown_seconds - elapsed
        if remaining > 0:
            logger.info(
                "Cooldown cooldown active plate=%s remaining=%.1fs last_alert_id=%s",
                plate_number,
                remaining,
                latest.id,
            )
            return True, latest, remaining
        return False, latest, 0.0
