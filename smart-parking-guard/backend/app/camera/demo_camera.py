"""Demo camera that reads images/videos from media_files SQL table."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from sqlalchemy.orm import Session

from app.camera.base import CameraService
from app.core.logging import get_logger
from app.database.session import SessionLocal
from app.models.media_file import MediaFile
from app.services.media_service import MediaService

logger = get_logger(__name__)


class DemoCameraService(CameraService):
    """
    Camera-independent demo source backed by media_files rows (category=demo).

    Insert demo assets into media_files with category='demo' and media_type image/video.
    """

    def __init__(
        self,
        *,
        db: Session | None = None,
        frame_hold_seconds: float = 0.0,
        name: str = "Demo Camera",
    ) -> None:
        self._db = db
        self._frame_hold_seconds = frame_hold_seconds
        self.name = name

        self._mode: str | None = None
        self._image_rows: list[MediaFile] = []
        self._video_row: MediaFile | None = None
        self._video_temp_path: Path | None = None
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

        db_ctx = self._db if self._db is not None else SessionLocal()
        close_db = self._db is None
        try:
            media = MediaService(db_ctx)
            image_rows = media.list_demo_images()
            if image_rows:
                self._mode = "images"
                self._image_rows = image_rows
                self._image_index = 0
                self._connected = True
                self._status = "online"
                self._last_error = None
                self._last_connected_at = time.time()
                logger.info("Demo camera connected (images=%s from media_files)", len(image_rows))
                return

            video_rows = media.list_demo_videos()
            if video_rows:
                if not self._open_video_row(video_rows[0]):
                    self._fail(f"Unable to open demo video media id={video_rows[0].id}")
                    return
                self._mode = "video"
                self._video_row = video_rows[0]
                self._connected = True
                self._status = "online"
                self._last_error = None
                self._last_connected_at = time.time()
                logger.info("Demo camera connected (video media_id=%s)", video_rows[0].id)
                return
        finally:
            if close_db:
                db_ctx.close()

        self._fail("No demo media found in media_files (category='demo')")

    def disconnect(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        if self._video_temp_path is not None and self._video_temp_path.exists():
            try:
                self._video_temp_path.unlink()
            except OSError:
                pass
        self._video_temp_path = None
        self._connected = False
        self._mode = None
        self._image_rows = []
        self._video_row = None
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
                "source": "media_files",
                "frame_count_hint": len(self._image_rows) if self._mode == "images" else None,
                "last_error": self._last_error,
                "last_connected_at": self._last_connected_at,
                "has_latest_frame": self._latest_frame is not None,
            }
        )
        return info

    def _next_image_frame(self) -> np.ndarray | None:
        if not self._image_rows:
            return None
        row = self._image_rows[self._image_index % len(self._image_rows)]
        self._image_index += 1
        frame = self._decode_image_bytes(row.data)
        if frame is None:
            logger.error("Failed to decode demo image media_id=%s", row.id)
            self._fail(f"Failed to decode demo image media_id={row.id}")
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
            self._capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self._capture.read()
            if not ok or frame is None:
                logger.warning("Demo video ended and could not rewind; reconnecting")
                if not self.reconnect():
                    return None
                return self.get_frame()
        self._latest_frame = frame
        return frame.copy()

    def _decode_image_bytes(self, data: bytes) -> np.ndarray | None:
        arr = np.frombuffer(data, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)

    def _open_video_row(self, row: MediaFile) -> bool:
        suffix = Path(row.file_name or "demo.mp4").suffix or ".mp4"
        temp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        temp.write(row.data)
        temp.flush()
        temp.close()
        self._video_temp_path = Path(temp.name)
        capture = cv2.VideoCapture(str(self._video_temp_path))
        if not capture.isOpened():
            capture.release()
            return False
        self._capture = capture
        return True

    def _fail(self, message: str) -> None:
        self._connected = False
        self._status = "error"
        self._last_error = message
        logger.error("Demo camera error: %s", message)
