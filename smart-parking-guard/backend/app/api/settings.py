"""Application settings endpoints for the mobile Settings screen."""

from fastapi import APIRouter

from app.camera.manager import camera_manager
from app.core.config import get_settings
from app.core.runtime_settings import get_runtime_settings
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest

router = APIRouter(prefix="/settings", tags=["settings"])


def _response() -> SettingsResponse:
    return SettingsResponse.model_validate(get_runtime_settings().public_dict())


@router.get("", response_model=SettingsResponse)
def get_app_settings() -> SettingsResponse:
    """
    Return current runtime settings.

    Camera password is never included — only `hasCameraPassword`.
    """
    return _response()


@router.put("", response_model=SettingsResponse)
def update_app_settings(payload: SettingsUpdateRequest) -> SettingsResponse:
    """
    Update detection thresholds, cooldown, live loop, and optional camera config.

    Changing camera type/URL reconnects the camera manager.
    """
    runtime = get_runtime_settings()
    data = payload.model_dump(exclude_unset=True)
    camera_keys = {"camera_type", "camera_url", "camera_username", "camera_password"}
    camera_changed = any(k in data for k in camera_keys)

    runtime.update(**data)
    runtime.apply_to_detectors()

    if camera_changed:
        state = runtime.get()
        base = get_settings()
        camera_settings = base.model_copy(
            update={
                "camera_type": state.camera_type,
                "camera_url": state.camera_url,
                "camera_username": state.camera_username,
                "camera_password": state.camera_password,
            }
        )
        camera_manager.stop()
        camera_manager.start(camera_settings)

    return _response()
