"""Camera service factory — selects implementation from configuration."""

from app.camera.base import CameraService
from app.camera.demo_camera import DemoCameraService
from app.camera.ip_camera import IPCameraService
from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_camera_service(settings: Settings) -> CameraService:
    """
    Build the configured CameraService.

    Changing cameras only requires env/config changes — not pipeline changes.
    """
    camera_type = (settings.camera_type or "demo").strip().lower()

    if camera_type == "demo":
        logger.info("Creating DemoCameraService")
        return DemoCameraService(
            images_dir=settings.demo_images_dir,
            videos_dir=settings.demo_videos_dir,
            name="Demo Camera",
        )

    if camera_type in {"http", "rtsp", "ip"}:
        logger.info("Creating IPCameraService type=%s", camera_type)
        return IPCameraService(
            stream_url=settings.camera_url,
            camera_type=camera_type,
            username=settings.camera_username,
            password=settings.camera_password,
            name=f"{camera_type.upper()} Camera",
        )

    raise ValueError(
        f"Unsupported CAMERA_TYPE={settings.camera_type!r}. "
        "Use one of: demo, http, rtsp, ip"
    )
