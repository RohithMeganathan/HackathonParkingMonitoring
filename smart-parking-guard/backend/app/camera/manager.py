"""Process-wide camera manager (singleton-style)."""

from __future__ import annotations

from datetime import datetime, timezone

from app.camera.base import CameraService
from app.camera.factory import create_camera_service
from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CameraManager:
    """Owns the active CameraService lifecycle for the API process."""

    def __init__(self) -> None:
        self._camera: CameraService | None = None
        self._init_error: str | None = None

    @property
    def camera(self) -> CameraService | None:
        return self._camera

    def start(self, settings: Settings | None = None) -> None:
        """Create and connect the configured camera. Failures are logged, not raised."""
        settings = settings or get_settings()
        try:
            self._camera = create_camera_service(settings)
            self._camera.connect()
            if self._camera.is_available():
                logger.info("Camera manager online type=%s", self._camera.camera_type)
                self._init_error = None
            else:
                self._init_error = getattr(self._camera, "last_error", None) or "Camera unavailable"
                logger.warning("Camera manager started but camera unavailable: %s", self._init_error)
        except Exception as exc:  # noqa: BLE001 — backend must stay up
            self._init_error = str(exc)
            self._camera = None
            logger.exception("Camera manager failed to start: %s", exc)

    def stop(self) -> None:
        if self._camera is not None:
            try:
                self._camera.disconnect()
            except Exception:  # noqa: BLE001
                logger.exception("Error while disconnecting camera")
        self._camera = None

    def test_connection(self) -> dict:
        """Reconnect / grab a frame and return a test result payload."""
        if self._camera is None:
            self.start()

        if self._camera is None:
            return {
                "success": False,
                "status": "error",
                "message": self._init_error or "Camera not initialized",
                "frame_captured": False,
            }

        ok = self._camera.reconnect() if not self._camera.is_available() else True
        if not ok and not self._camera.is_available():
            return {
                "success": False,
                "status": self._camera.status,
                "message": getattr(self._camera, "last_error", None) or "Reconnect failed",
                "frame_captured": False,
                "camera_type": self._camera.camera_type,
            }

        frame = self._camera.get_frame()
        captured = frame is not None
        if not captured:
            return {
                "success": False,
                "status": self._camera.status,
                "message": "Connected but no frame captured",
                "frame_captured": False,
                "camera_type": self._camera.camera_type,
            }

        h, w = frame.shape[:2]
        return {
            "success": True,
            "status": self._camera.status,
            "message": "Camera test succeeded",
            "frame_captured": True,
            "frame_width": int(w),
            "frame_height": int(h),
            "camera_type": self._camera.camera_type,
        }

    def status_payload(self) -> list[dict]:
        """Return camera status list (serialized to camelCase by response schema)."""
        if self._camera is None:
            return [
                {
                    "id": "primary-camera",
                    "name": "Primary Camera",
                    "location": "Reserved Parking",
                    "status": "error" if self._init_error else "offline",
                    "stream_url": None,
                    "last_frame_url": None,
                    "last_seen_at": None,
                    "camera_type": get_settings().camera_type,
                    "available": False,
                    "last_error": self._init_error,
                    "has_latest_frame": False,
                }
            ]

        info = self._camera.get_status_info()
        last_connected = info.get("last_connected_at")
        last_seen = None
        if isinstance(last_connected, (int, float)):
            last_seen = datetime.fromtimestamp(last_connected, tz=timezone.utc).isoformat()

        return [
            {
                "id": info.get("id", "primary-camera"),
                "name": info.get("name", "Primary Camera"),
                "location": "Reserved Parking",
                "status": info.get("status", "offline"),
                "stream_url": info.get("stream_url"),
                "last_frame_url": None,
                "last_seen_at": last_seen,
                "camera_type": info.get("camera_type"),
                "available": bool(info.get("available")),
                "last_error": info.get("last_error"),
                "mode": info.get("mode"),
                "has_latest_frame": bool(info.get("has_latest_frame")),
            }
        ]


camera_manager = CameraManager()
