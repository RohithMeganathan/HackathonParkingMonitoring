"""Camera package exports."""

from app.camera.base import CameraService
from app.camera.demo_camera import DemoCameraService
from app.camera.factory import create_camera_service
from app.camera.ip_camera import IPCameraService
from app.camera.manager import camera_manager

__all__ = [
    "CameraService",
    "DemoCameraService",
    "IPCameraService",
    "camera_manager",
    "create_camera_service",
]
