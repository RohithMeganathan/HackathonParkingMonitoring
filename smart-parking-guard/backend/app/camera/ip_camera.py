"""HTTP / RTSP IP camera acquisition via OpenCV."""

from __future__ import annotations

import time
from urllib.parse import quote, urlparse, urlunparse

import cv2
import numpy as np

from app.camera.base import CameraService
from app.core.logging import get_logger

logger = get_logger(__name__)


def build_stream_url(
    url: str,
    username: str = "",
    password: str = "",
) -> str:
    """
    Inject credentials into a stream URL when provided separately.

    Never log the returned URL if it may contain credentials.
    """
    if not url:
        return url
    if not username:
        return url

    parsed = urlparse(url)
    if parsed.username:
        # Credentials already embedded in CAMERA_URL.
        return url

    user = quote(username, safe="")
    pwd = quote(password, safe="") if password else ""
    auth = f"{user}:{pwd}" if password else user
    netloc = f"{auth}@{parsed.hostname}"
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"
    return urlunparse(parsed._replace(netloc=netloc))


def redact_url(url: str) -> str:
    """Remove credentials from a URL for safe logging."""
    if not url:
        return url
    parsed = urlparse(url)
    if not parsed.username and not parsed.password:
        return url
    host = parsed.hostname or ""
    if parsed.port:
        host = f"{host}:{parsed.port}"
    netloc = f"***:***@{host}" if parsed.password or parsed.username else host
    return urlunparse(parsed._replace(netloc=netloc))


class IPCameraService(CameraService):
    """OpenCV-backed HTTP/RTSP camera (ESP32-CAM, Tapo, Hikvision, Dahua, etc.)."""

    def __init__(
        self,
        stream_url: str,
        camera_type: str = "rtsp",
        *,
        username: str = "",
        password: str = "",
        name: str = "IP Camera",
        open_timeout_ms: int = 5000,
        read_timeout_ms: int = 5000,
        max_reconnect_attempts: int = 3,
    ) -> None:
        if camera_type.lower() not in {"http", "rtsp", "ip"}:
            raise ValueError(f"Unsupported IP camera type: {camera_type}")

        self._configured_type = "http" if camera_type.lower() == "http" else "rtsp"
        if camera_type.lower() == "ip":
            # Infer from URL scheme when type is generic "ip".
            scheme = urlparse(stream_url).scheme.lower()
            self._configured_type = "http" if scheme in {"http", "https"} else "rtsp"

        self._raw_url = stream_url
        self._username = username
        self._password = password
        self._stream_url = build_stream_url(stream_url, username, password)
        self.name = name
        self._open_timeout_ms = open_timeout_ms
        self._read_timeout_ms = read_timeout_ms
        self._max_reconnect_attempts = max_reconnect_attempts

        self._capture: cv2.VideoCapture | None = None
        self._latest_frame: np.ndarray | None = None
        self._connected = False
        self._status = "offline"
        self._last_error: str | None = None
        self._last_connected_at: float | None = None

    @property
    def camera_type(self) -> str:
        return self._configured_type

    @property
    def status(self) -> str:
        return self._status

    @property
    def last_error(self) -> str | None:
        return self._last_error

    @property
    def last_connected_at(self) -> float | None:
        return self._last_connected_at

    def connect(self) -> None:
        self._status = "connecting"
        self.disconnect()

        if not self._stream_url:
            self._fail("CAMERA_URL is empty")
            return

        safe_url = redact_url(self._stream_url)
        logger.info("Connecting IP camera type=%s url=%s", self._configured_type, safe_url)

        capture = cv2.VideoCapture(self._stream_url)
        # Best-effort timeouts (backend-dependent; ignored if unsupported).
        try:
            capture.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, float(self._open_timeout_ms))
            capture.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, float(self._read_timeout_ms))
        except Exception:  # noqa: BLE001
            logger.debug("OpenCV timeout properties not supported on this build")

        if not capture.isOpened():
            capture.release()
            self._fail(f"Failed to open stream: {safe_url}")
            return

        ok, frame = capture.read()
        if not ok or frame is None:
            capture.release()
            self._fail(f"Connected but failed to read first frame: {safe_url}")
            return

        self._capture = capture
        self._latest_frame = frame
        self._connected = True
        self._status = "online"
        self._last_error = None
        self._last_connected_at = time.time()
        logger.info("IP camera connected type=%s", self._configured_type)

    def disconnect(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        self._connected = False
        if self._status != "error":
            self._status = "offline"
        logger.info("IP camera disconnected type=%s", self._configured_type)

    def is_available(self) -> bool:
        return (
            self._connected
            and self._status == "online"
            and self._capture is not None
            and self._capture.isOpened()
        )

    def get_frame(self) -> np.ndarray | None:
        if not self.is_available() or self._capture is None:
            return None

        ok, frame = self._capture.read()
        if not ok or frame is None:
            logger.warning("IP camera frame read failed; attempting reconnect")
            if self.reconnect():
                return self.get_latest_frame()
            return None

        self._latest_frame = frame
        return frame.copy()

    def get_latest_frame(self) -> np.ndarray | None:
        if self._latest_frame is None:
            return None
        return self._latest_frame.copy()

    def reconnect(self) -> bool:
        logger.info(
            "IP camera reconnecting (max_attempts=%s)",
            self._max_reconnect_attempts,
        )
        for attempt in range(1, self._max_reconnect_attempts + 1):
            try:
                self.connect()
                if self.is_available():
                    logger.info("IP camera reconnected on attempt %s", attempt)
                    return True
            except Exception as exc:  # noqa: BLE001
                self._fail(str(exc))
            time.sleep(min(attempt, 3))
        logger.error("IP camera reconnect failed after %s attempts", self._max_reconnect_attempts)
        return False

    def get_status_info(self) -> dict:
        info = super().get_status_info()
        info.update(
            {
                "id": "ip-camera",
                "name": self.name,
                "stream_url": redact_url(self._stream_url),
                "last_error": self._last_error,
                "last_connected_at": self._last_connected_at,
                "has_latest_frame": self._latest_frame is not None,
            }
        )
        return info

    def _fail(self, message: str) -> None:
        self._connected = False
        self._status = "error"
        self._last_error = message
        logger.error("IP camera error: %s", message)
