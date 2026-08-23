"""Live WebSocket hub for multi-client broadcasting."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect, WebSocketState

from app.core.logging import get_logger

logger = get_logger(__name__)


class LiveHub:
    """
    Manage multiple `/ws/live` clients and broadcast detection/alert events.

    Unauthorized vehicle events are sent immediately to all connected clients.
    """

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None

    @property
    def client_count(self) -> int:
        return len(self._connections)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._loop = asyncio.get_running_loop()
        async with self._lock:
            self._connections.add(websocket)
        logger.info("WebSocket client connected clients=%s", self.client_count)
        await self.send_personal(
            websocket,
            {
                "event": "system_status",
                "online": True,
                "timestamp": _utc_now_iso(),
                "clients": self.client_count,
            },
        )

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)
        logger.info("WebSocket client disconnected clients=%s", self.client_count)

    async def send_personal(self, websocket: WebSocket, payload: dict[str, Any]) -> None:
        if websocket.client_state != WebSocketState.CONNECTED:
            return
        await websocket.send_text(json.dumps(payload, default=str))

    async def broadcast(self, payload: dict[str, Any]) -> None:
        """Async broadcast to all connected clients."""
        message = json.dumps(payload, default=str)
        async with self._lock:
            targets = list(self._connections)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                if ws.client_state == WebSocketState.CONNECTED:
                    await ws.send_text(message)
                else:
                    dead.append(ws)
            except Exception:  # noqa: BLE001
                logger.exception("WebSocket send failed")
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.discard(ws)

    def broadcast_threadsafe(self, payload: dict[str, Any]) -> None:
        """
        Broadcast from sync code (pipeline / services running in threadpool).

        Drops the event if no event loop is available yet.
        """
        loop = self._loop
        if loop is None or not loop.is_running():
            logger.debug(
                "WebSocket broadcast skipped (no loop) event=%s",
                payload.get("event"),
            )
            return

        coro = self.broadcast(payload)
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None

        # Same-loop call (e.g. TestClient): schedule task, never block.
        if running is loop:
            loop.create_task(coro)
            return

        fut = asyncio.run_coroutine_threadsafe(coro, loop)
        try:
            fut.result(timeout=2.0)
        except Exception:  # noqa: BLE001
            logger.exception(
                "WebSocket threadsafe broadcast failed event=%s",
                payload.get("event"),
            )


live_hub = LiveHub()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_vehicle_event(
    event: str,
    *,
    plate_number: str,
    confidence: float,
    zone: str = "Reserved Parking",
    vehicle_confidence: float | None = None,
    owner_name: str | None = None,
    vehicle_type: str | None = None,
    camera_name: str = "Primary Camera",
    image_url: str | None = None,
    plate_image_url: str | None = None,
    timestamp: str | None = None,
    bounding_box: dict[str, Any] | None = None,
    zone_polygon: list[dict[str, float]] | None = None,
    frame_width: int | None = None,
    frame_height: int | None = None,
    alert_id: int | str | None = None,
    authorized: bool | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "event": event,
        "plateNumber": plate_number,
        "confidence": float(confidence),
        "zone": zone,
        "cameraName": camera_name,
        "timestamp": timestamp or _utc_now_iso(),
    }
    if authorized is not None:
        payload["authorized"] = bool(authorized)
    if owner_name is not None:
        payload["ownerName"] = owner_name
    if vehicle_type is not None:
        payload["vehicleType"] = vehicle_type
    if vehicle_confidence is not None:
        payload["vehicleConfidence"] = float(vehicle_confidence)
    if image_url is not None:
        payload["imageUrl"] = image_url
    if plate_image_url is not None:
        payload["plateImageUrl"] = plate_image_url
    if bounding_box is not None:
        payload["boundingBox"] = bounding_box
    if zone_polygon is not None:
        payload["zonePolygon"] = zone_polygon
    if frame_width is not None:
        payload["frameWidth"] = int(frame_width)
    if frame_height is not None:
        payload["frameHeight"] = int(frame_height)
    if alert_id is not None:
        payload["alertId"] = str(alert_id)
    return payload


def build_frame_update_event(
    *,
    image_url: str,
    frame_width: int,
    frame_height: int,
    vehicle_detected: bool = False,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Push a fresh camera JPEG every cycle so the mobile feed does not freeze."""
    return {
        "event": "frame_update",
        "imageUrl": image_url,
        "frameWidth": int(frame_width),
        "frameHeight": int(frame_height),
        "vehicleDetected": bool(vehicle_detected),
        "timestamp": timestamp or _utc_now_iso(),
    }


def build_camera_status_event(
    *,
    camera_id: str,
    status: str,
    timestamp: str | None = None,
) -> dict[str, Any]:
    return {
        "event": "camera_status",
        "cameraId": camera_id,
        "status": status,
        "timestamp": timestamp or _utc_now_iso(),
    }


def build_system_status_event(*, online: bool = True) -> dict[str, Any]:
    return {
        "event": "system_status",
        "online": online,
        "timestamp": _utc_now_iso(),
    }


def build_alert_status_event(
    *,
    alert_id: int | str,
    status: str,
    timestamp: str | None = None,
) -> dict[str, Any]:
    return {
        "event": "alert_status_changed",
        "alertId": str(alert_id),
        "status": status,
        "timestamp": timestamp or _utc_now_iso(),
    }


def build_alert_updated_event(
    *,
    alert_id: int | str,
    plate_number: str,
    status: str,
    sighting_count: int,
    last_seen_at: datetime | str | None = None,
    image_url: str | None = None,
    plate_image_url: str | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    if isinstance(last_seen_at, datetime):
        last_seen = last_seen_at.isoformat()
    else:
        last_seen = last_seen_at or _utc_now_iso()
    payload: dict[str, Any] = {
        "event": "alert_updated",
        "alertId": str(alert_id),
        "plateNumber": plate_number,
        "status": status,
        "sightingCount": int(sighting_count),
        "lastSeenAt": last_seen,
        "timestamp": timestamp or _utc_now_iso(),
    }
    if image_url is not None:
        payload["imageUrl"] = image_url
    if plate_image_url is not None:
        payload["plateImageUrl"] = plate_image_url
    return payload
