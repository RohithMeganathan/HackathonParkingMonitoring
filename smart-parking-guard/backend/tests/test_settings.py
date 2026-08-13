"""Settings API tests — thresholds/cooldown without exposing camera password."""

from fastapi.testclient import TestClient

from app.core.runtime_settings import get_runtime_settings


def test_get_settings_shape(client: TestClient) -> None:
    get_runtime_settings().reset_from_env()
    response = client.get("/api/settings")
    assert response.status_code == 200
    body = response.json()
    assert "vehicleConfidenceThreshold" in body
    assert "ocrConfidenceThreshold" in body
    assert "detectionCooldownSeconds" in body
    assert "cameraType" in body
    assert "hasCameraPassword" in body
    assert "cameraPassword" not in body


def test_update_thresholds_and_cooldown(client: TestClient) -> None:
    get_runtime_settings().reset_from_env()
    response = client.put(
        "/api/settings",
        json={
            "vehicleConfidenceThreshold": 0.72,
            "ocrConfidenceThreshold": 0.55,
            "detectionCooldownSeconds": 45,
            "liveIntervalSeconds": 4,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["vehicleConfidenceThreshold"] == 0.72
    assert body["ocrConfidenceThreshold"] == 0.55
    assert body["detectionCooldownSeconds"] == 45
    assert body["liveIntervalSeconds"] == 4

    # Runtime store reflects the change for cooldown consumers.
    state = get_runtime_settings().get()
    assert state.detection_cooldown_seconds == 45
    assert state.vehicle_confidence_threshold == 0.72


def test_camera_password_not_returned(client: TestClient) -> None:
    get_runtime_settings().reset_from_env()
    response = client.put(
        "/api/settings",
        json={
            "cameraType": "demo",
            "cameraPassword": "super-secret-password",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "cameraPassword" not in body
    assert body["hasCameraPassword"] is True
    # Empty password on update should leave existing secret intact.
    again = client.put("/api/settings", json={"cameraPassword": ""})
    assert again.status_code == 200
    assert again.json()["hasCameraPassword"] is True
