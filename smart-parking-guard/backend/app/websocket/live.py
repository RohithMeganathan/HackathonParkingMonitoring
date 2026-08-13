"""WebSocket live feed endpoint."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.camera.manager import camera_manager
from app.core.logging import get_logger
from app.websocket.hub import (
    build_camera_status_event,
    build_system_status_event,
    live_hub,
)

logger = get_logger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/live")
async def websocket_live(websocket: WebSocket) -> None:
    """
    Live multi-client feed.

    Broadcasts: vehicle_detected, authorized_vehicle, unauthorized_vehicle,
    camera_status, system_status, alert_status_changed.
    """
    # Optional token query param accepted for mobile compatibility (auth later).
    _token = websocket.query_params.get("token")
    await live_hub.connect(websocket)

    # Push current camera status immediately.
    camera = camera_manager.camera
    status = camera.status if camera is not None else "offline"
    camera_id = "demo-camera"
    if camera is not None:
        info = camera.get_status_info()
        camera_id = str(info.get("id") or camera_id)
        status = str(info.get("status") or status)
    await live_hub.send_personal(
        websocket,
        build_camera_status_event(camera_id=camera_id, status=status),
    )

    try:
        while True:
            # Keep connection alive; clients may send pings/acks.
            message = await websocket.receive_text()
            if message.strip().lower() in {"ping", '{"type":"ping"}'}:
                await live_hub.send_personal(
                    websocket,
                    build_system_status_event(online=True),
                )
    except WebSocketDisconnect:
        await live_hub.disconnect(websocket)
    except Exception:  # noqa: BLE001
        logger.exception("WebSocket live handler error")
        await live_hub.disconnect(websocket)
