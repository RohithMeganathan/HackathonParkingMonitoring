"""Parking zone CRUD API tests."""

from fastapi.testclient import TestClient


def _zone_payload(**overrides):
    payload = {
        "name": "Reserved Parking",
        "cameraId": "demo-camera",
        "coordinates": [[100, 100], [500, 100], [500, 400], [100, 400]],
        "active": True,
    }
    payload.update(overrides)
    return payload


def test_create_list_get_zone(client: TestClient) -> None:
    created = client.post("/api/parking-zones", json=_zone_payload())
    assert created.status_code == 201
    body = created.json()
    assert body["name"] == "Reserved Parking"
    assert body["cameraId"] == "demo-camera"
    assert len(body["coordinates"]) == 4
    assert body["polygon"][0] == {"x": 100.0, "y": 100.0}

    listed = client.get("/api/parking-zones")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == body["id"]

    fetched = client.get(f"/api/parking-zones/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Reserved Parking"


def test_contains_point_endpoint(client: TestClient) -> None:
    zone_id = client.post("/api/parking-zones", json=_zone_payload()).json()["id"]

    inside = client.post(f"/api/parking-zones/{zone_id}/contains", json={"x": 300, "y": 250})
    assert inside.status_code == 200
    assert inside.json()["inside"] is True
    assert inside.json()["zoneName"] == "Reserved Parking"

    outside = client.post(f"/api/parking-zones/{zone_id}/contains", json={"x": 10, "y": 10})
    assert outside.status_code == 200
    assert outside.json()["inside"] is False


def test_update_and_delete_zone(client: TestClient) -> None:
    zone_id = client.post("/api/parking-zones", json=_zone_payload()).json()["id"]

    updated = client.put(
        f"/api/parking-zones/{zone_id}",
        json={"name": "Executive Parking", "active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Executive Parking"
    assert updated.json()["active"] is False

    deleted = client.delete(f"/api/parking-zones/{zone_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/parking-zones/{zone_id}").status_code == 404


def test_create_zone_with_polygon_alias(client: TestClient) -> None:
    response = client.post(
        "/api/parking-zones",
        json={
            "name": "Mobile Zone",
            "cameraId": "demo-camera",
            "polygon": [
                {"x": 0.1, "y": 0.1},
                {"x": 0.9, "y": 0.1},
                {"x": 0.9, "y": 0.9},
                {"x": 0.1, "y": 0.9},
            ],
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["cameraName"]
    assert len(body["polygon"]) == 4
    assert body["coordinates"][0] == [0.1, 0.1]


def test_invalid_polygon_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/parking-zones",
        json={"name": "Bad", "coordinates": [[0, 0], [1, 1]], "active": True},
    )
    assert response.status_code == 422
