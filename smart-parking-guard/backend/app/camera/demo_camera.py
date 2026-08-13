"""Demo camera that reads local images or video files."""

from __future__ import annotations

import time
from pathlib import Path

import cv2
import numpy as np

from app.camera.base import CameraService
from app.core.logging import get_logger
from app.utils.paths import resolve_project_path

logger = get_logger(__name__)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


class DemoCameraService(CameraService):
    """
    Camera-independent demo source for end-to-end testing without hardware.

    Preference order:
    1. Images in demo/images/
    2. First video in demo/videos/
    """

    def __init__(
        self,
        images_dir: str,
        videos_dir: str,
        *,
        frame_hold_seconds: float = 0.0,
        name: str = "Demo Camera",
    ) -> None:
        self._images_dir = resolve_project_path(images_dir)
        self._videos_dir = resolve_project_path(videos_dir)
        self._frame_hold_seconds = frame_hold_seconds
        self.name = name

        self._mode: str | None = None
        self._image_paths: list[Path] = []
        self._image_index = 0
        self._capture: cv2.VideoCapture | None = None
        self._latest_frame: np.ndarray | None = None
        self._connected = False
        self._status = "offline"
        self._last_error: str | None = None
        self._last_connected_at: float | None = None

    @property
    def camera_type(self) -> str:
        return "demo"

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

        image_paths = self._discover_images()
        if image_paths:
            self._mode = "images"
            self._image_paths = image_paths
            self._image_index = 0
            self._connected = True
            self._status = "online"
            self._last_error = None
            self._last_connected_at = time.time()
            logger.info(
                "Demo camera connected (images=%s dir=%s)",
                len(image_paths),
                self._images_dir,
            )
            return

        video_path = self._discover_video()
        if video_path is not None:
            capture = cv2.VideoCapture(str(video_path))
            if not capture.isOpened():
                capture.release()
                self._fail(f"Unable to open demo video: {video_path}")
                return
            self._mode = "video"
            self._capture = capture
            self._connected = True
            self._status = "online"
            self._last_error = None
            self._last_connected_at = time.time()
            logger.info("Demo camera connected (video=%s)", video_path)
            return

        self._fail(
            f"No demo assets found in {self._images_dir} or {self._videos_dir}"
        )

    def disconnect(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        self._connected = False
        self._mode = None
        self._image_paths = []
        self._image_index = 0
        if self._status != "error":
            self._status = "offline"
        logger.info("Demo camera disconnected")

    def is_available(self) -> bool:
        return self._connected and self._status == "online"

    def get_frame(self) -> np.ndarray | None:
        if not self.is_available():
            return None

        if self._mode == "images":
            return self._next_image_frame()
        if self._mode == "video":
            return self._next_video_frame()
        return None

    def get_latest_frame(self) -> np.ndarray | None:
        if self._latest_frame is None:
            return None
        return self._latest_frame.copy()

    def reconnect(self) -> bool:
        logger.info("Demo camera reconnecting")
        try:
            self.connect()
            return self.is_available()
        except Exception as exc:  # noqa: BLE001 — keep backend alive
            self._fail(str(exc))
            return False

    def get_status_info(self) -> dict:
        info = super().get_status_info()
        info.update(
            {
                "id": "demo-camera",
                "name": self.name,
                "mode": self._mode,
                "images_dir": str(self._images_dir),
                "videos_dir": str(self._videos_dir),
                "frame_count_hint": len(self._image_paths) if self._mode == "images" else None,
                "last_error": self._last_error,
                "last_connected_at": self._last_connected_at,
                "has_latest_frame": self._latest_frame is not None,
            }
        )
        return info

    def _next_image_frame(self) -> np.ndarray | None:
        if not self._image_paths:
            return None
        path = self._image_paths[self._image_index % len(self._image_paths)]
        self._image_index += 1
        frame = cv2.imread(str(path))
        if frame is None:
            logger.error("Failed to read demo image: %s", path)
            self._fail(f"Failed to read demo image: {path}")
            return None
        self._latest_frame = frame
        if self._frame_hold_seconds > 0:
            time.sleep(self._frame_hold_seconds)
        return frame.copy()

    def _next_video_frame(self) -> np.ndarray | None:
        if self._capture is None:
            return None
        ok, frame = self._capture.read()
        if not ok or frame is None:
            # Loop video for continuous demo.
            self._capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self._capture.read()
            if not ok or frame is None:
                logger.warning("Demo video ended and could not rewind; reconnecting")
                if not self.reconnect():
                    return None
                return self.get_frame()
        self._latest_frame = frame
        return frame.copy()

    def _discover_images(self) -> list[Path]:
        if not self._images_dir.exists():
            return []
        return [
            p
            for p in sorted(self._images_dir.iterdir())
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        ]

    def _discover_video(self) -> Path | None:
        if not self._videos_dir.exists():
            return None
        for path in sorted(self._videos_dir.iterdir()):
            if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS:
                return path
        return None

    def _fail(self, message: str) -> None:
        self._connected = False
        self._status = "error"
        self._last_error = message
        logger.error("Demo camera error: %s", message)
