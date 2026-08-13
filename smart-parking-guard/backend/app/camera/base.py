"""Abstract camera acquisition interface."""

from abc import ABC, abstractmethod
from typing import Any

import numpy as np


class CameraService(ABC):
    """
    Manufacturer-agnostic camera interface.

    Implementations: DemoCameraService, IPCameraService (HTTP/RTSP).
    Downstream AI pipeline must not care which implementation is used.
    """

    @abstractmethod
    def connect(self) -> None:
        """Open the camera / stream / demo source."""

    @abstractmethod
    def disconnect(self) -> None:
        """Release resources."""

    @abstractmethod
    def is_available(self) -> bool:
        """Return True when frames can be acquired."""

    @abstractmethod
    def get_frame(self) -> np.ndarray | None:
        """
        Acquire the next frame (BGR numpy array).

        Returns None when a frame cannot be read.
        """

    @abstractmethod
    def get_latest_frame(self) -> np.ndarray | None:
        """Return the most recently successful frame, if any."""

    @abstractmethod
    def reconnect(self) -> bool:
        """Attempt reconnect after failure. Return True on success."""

    @property
    @abstractmethod
    def camera_type(self) -> str:
        """Configured camera type (demo/http/rtsp)."""

    @property
    @abstractmethod
    def status(self) -> str:
        """Human-readable connection status: online|offline|connecting|error."""

    def get_status_info(self) -> dict[str, Any]:
        """Structured status payload for APIs."""
        return {
            "camera_type": self.camera_type,
            "status": self.status,
            "available": self.is_available(),
        }
