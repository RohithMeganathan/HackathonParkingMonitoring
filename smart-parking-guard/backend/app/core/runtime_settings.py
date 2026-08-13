"""Mutable runtime settings for the Settings screen (overrides env defaults)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from threading import RLock
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RuntimeSettingsState:
    camera_type: str
    camera_url: str
    camera_username: str
    # Password kept in memory only; never serialized to API responses.
    camera_password: str
    vehicle_confidence_threshold: float
    ocr_confidence_threshold: float
    license_plate_confidence_threshold: float
    detection_cooldown_seconds: int
    live_monitoring_enabled: bool
    live_interval_seconds: float


class RuntimeSettings:
    """Process-wide mutable config used by AI / cooldown / live monitoring."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._state = self._from_env()

    def _from_env(self) -> RuntimeSettingsState:
        s = get_settings()
        return RuntimeSettingsState(
            camera_type=s.camera_type,
            camera_url=s.camera_url or "",
            camera_username=s.camera_username or "",
            camera_password=s.camera_password or "",
            vehicle_confidence_threshold=float(s.vehicle_confidence_threshold),
            ocr_confidence_threshold=float(s.ocr_confidence_threshold),
            license_plate_confidence_threshold=float(s.license_plate_confidence_threshold),
            detection_cooldown_seconds=int(s.detection_cooldown_seconds),
            live_monitoring_enabled=bool(s.live_monitoring_enabled),
            live_interval_seconds=float(s.live_interval_seconds),
        )

    def reset_from_env(self) -> None:
        with self._lock:
            self._state = self._from_env()

    def get(self) -> RuntimeSettingsState:
        with self._lock:
            return RuntimeSettingsState(**asdict(self._state))

    def public_dict(self) -> dict[str, Any]:
        s = get_settings()
        state = self.get()
        return {
            "app_name": s.app_name,
            "app_env": s.app_env,
            "camera_type": state.camera_type,
            "camera_url": state.camera_url,
            "camera_username": state.camera_username,
            "has_camera_password": bool(state.camera_password),
            "vehicle_confidence_threshold": state.vehicle_confidence_threshold,
            "ocr_confidence_threshold": state.ocr_confidence_threshold,
            "license_plate_confidence_threshold": state.license_plate_confidence_threshold,
            "detection_cooldown_seconds": state.detection_cooldown_seconds,
            "live_monitoring_enabled": state.live_monitoring_enabled,
            "live_interval_seconds": state.live_interval_seconds,
        }

    def update(self, **changes: Any) -> RuntimeSettingsState:
        with self._lock:
            for key, value in changes.items():
                if value is None:
                    continue
                if not hasattr(self._state, key):
                    continue
                if key == "camera_password" and value == "":
                    # Empty string means "leave unchanged".
                    continue
                setattr(self._state, key, value)
            logger.info(
                "Runtime settings updated keys=%s",
                [k for k, v in changes.items() if v is not None and k != "camera_password"],
            )
            return RuntimeSettingsState(**asdict(self._state))

    def apply_to_detectors(self) -> None:
        """Push thresholds into loaded AI managers when available."""
        from app.ai.manager import (
            license_plate_detector_manager,
            ocr_service_manager,
            vehicle_detector_manager,
        )

        state = self.get()
        if vehicle_detector_manager.detector is not None:
            vehicle_detector_manager.detector.confidence_threshold = (
                state.vehicle_confidence_threshold
            )
        if license_plate_detector_manager.detector is not None:
            license_plate_detector_manager.detector.confidence_threshold = (
                state.license_plate_confidence_threshold
            )
        if ocr_service_manager.service is not None:
            ocr_service_manager.service.confidence_threshold = state.ocr_confidence_threshold


runtime_settings = RuntimeSettings()


def get_runtime_settings() -> RuntimeSettings:
    return runtime_settings
