"""WebSocket live hub tests."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.websocket.hub import build_vehicle_event, live_hub


def test_unauthorized_ws_payload_includes_alert_id() -> None:
    payload = build_vehicle_event(
        "unauthorized_vehicle",
        plate_number="TN01AB1234",
        confidence=0.94,
        alert_id=42,
        image_url="2026/08/12/frame.jpg",
    )
    assert payload["alertId"] == "42"
    assert payload["event"] == "unauthorized_vehicle"


def test_ws_live_connect_and_receive_system_status() -> None:
    with TestClient(app) as client:
        with client.websocket_connect("/ws/live") as ws:
            first = ws.receive_json()
            assert first["event"] == "system_status"
            assert first["online"] is True

            second = ws.receive_json()
            assert second["event"] == "camera_status"
            assert "status" in second

            payload = build_vehicle_event(
                "unauthorized_vehicle",
                plate_number="TN01AB1234",
                confidence=0.91,
                zone="Executive Parking",
            )
            live_hub.broadcast_threadsafe(payload)
            message = ws.receive_json()
            assert message["event"] == "unauthorized_vehicle"
            assert message["plateNumber"] == "TN01AB1234"
            assert message["zone"] == "Executive Parking"


def test_ws_live_supports_multiple_clients() -> None:
    with TestClient(app) as client:
        with client.websocket_connect("/ws/live") as ws1:
            ws1.receive_json()  # system
            ws1.receive_json()  # camera
            with client.websocket_connect("/ws/live") as ws2:
                ws2.receive_json()
                ws2.receive_json()
                assert live_hub.client_count >= 2
                live_hub.broadcast_threadsafe(
                    build_vehicle_event(
                        "authorized_vehicle",
                        plate_number="KA05MG7788",
                        confidence=0.8,
                    )
                )
                m1 = ws1.receive_json()
                m2 = ws2.receive_json()
                assert m1["event"] == "authorized_vehicle"
                assert m2["event"] == "authorized_vehicle"
