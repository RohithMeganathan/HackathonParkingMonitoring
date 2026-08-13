"""Live monitoring helpers and API tests."""

from fastapi.testclient import TestClient

from app.utils.geometry import pixel_bbox_to_normalized, polygon_to_normalized
from app.websocket.hub import build_vehicle_event


def test_pixel_bbox_normalized() -> None:
    box = pixel_bbox_to_normalized((100, 50, 300, 250), frame_width=1000, frame_height=500)
    assert box is not None
    assert box["x"] == 0.1
    assert box["y"] == 0.1
    assert box["width"] == 0.2
    assert box["height"] == 0.4


def test_polygon_normalized_pixels() -> None:
    points = polygon_to_normalized(
        [[100, 0], [900, 0], [900, 500], [100, 500]],
        frame_width=1000,
        frame_height=500,
    )
    assert points[0] == {"x": 0.1, "y": 0.0}
    assert points[2]["x"] == 0.9


def test_polygon_already_normalized() -> None:
    points = polygon_to_normalized(
        [[0.1, 0.2], [0.9, 0.2], [0.9, 0.8]],
        frame_width=1920,
        frame_height=1080,
    )
    assert points[0] == {"x": 0.1, "y": 0.2}


def test_vehicle_event_includes_overlay_fields() -> None:
    payload = build_vehicle_event(
        "unauthorized_vehicle",
        plate_number="TN01AB1234",
        confidence=0.91,
        bounding_box={
            "vehicle": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
            "plate": {"x": 0.2, "y": 0.5, "width": 0.1, "height": 0.05},
        },
        zone_polygon=[{"x": 0.1, "y": 0.6}, {"x": 0.9, "y": 0.6}, {"x": 0.9, "y": 0.95}],
        frame_width=1280,
        frame_height=720,
        image_url="live/latest_frame.jpg?t=1",
    )
    assert payload["boundingBox"]["vehicle"]["width"] == 0.3
    assert len(payload["zonePolygon"]) == 3
    assert payload["frameWidth"] == 1280
    assert payload["imageUrl"].startswith("live/")


def test_live_status_endpoint(client: TestClient) -> None:
    response = client.get("/api/live/status")
    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is False  # disabled in test conftest
    assert "intervalSeconds" in body
    assert "clients" in body
    assert "running" in body


def test_live_process_returns_structured_result(client: TestClient) -> None:
    """Live process always returns a structured payload (camera may be demo-online)."""
    response = client.post("/api/live/process")
    assert response.status_code == 200
    body = response.json()
    assert "ok" in body
    assert "message" in body
    assert "vehiclesFound" in body
