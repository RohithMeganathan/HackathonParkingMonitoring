"""Camera status and connection test endpoints."""

from fastapi import APIRouter

from app.camera.manager import camera_manager
from app.schemas.camera import CameraStatusItem, CameraTestRequest, CameraTestResponse

router = APIRouter(prefix="/camera", tags=["camera"])


@router.get("/status", response_model=list[CameraStatusItem])
def get_camera_status() -> list[CameraStatusItem]:
    """Return current camera connection status (supports multiple clients later)."""
    return [CameraStatusItem.model_validate(item) for item in camera_manager.status_payload()]


@router.post("/test", response_model=CameraTestResponse)
def test_camera_connection(payload: CameraTestRequest | None = None) -> CameraTestResponse:
    """
    Test the configured camera connection and capture one frame.

    cameraId is accepted for mobile compatibility; MVP uses the primary configured camera.
    """
    _ = payload  # reserved for multi-camera support
    result = camera_manager.test_connection()
    return CameraTestResponse.model_validate(result)
