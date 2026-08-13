"""Vehicle CRUD API and database tests."""

from fastapi.testclient import TestClient


def _create_payload(**overrides):
    payload = {
        "plateNumber": "tn 01 ab 1234",
        "ownerName": "Ada Lovelace",
        "employeeId": "E1001",
        "department": "Engineering",
        "vehicleType": "car",
        "authorized": True,
    }
    payload.update(overrides)
    return payload


def test_create_vehicle_normalizes_plate(client: TestClient) -> None:
    response = client.post("/api/vehicles", json=_create_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["plateNumber"] == "TN01AB1234"
    assert body["ownerName"] == "Ada Lovelace"
    assert body["authorized"] is True
    assert "id" in body


def test_list_and_get_vehicle(client: TestClient) -> None:
    created = client.post("/api/vehicles", json=_create_payload()).json()

    listed = client.get("/api/vehicles")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == created["id"]

    fetched = client.get(f"/api/vehicles/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["plateNumber"] == "TN01AB1234"


def test_duplicate_plate_conflict(client: TestClient) -> None:
    client.post("/api/vehicles", json=_create_payload())
    duplicate = client.post("/api/vehicles", json=_create_payload(ownerName="Other"))
    assert duplicate.status_code == 409


def test_update_and_delete_vehicle(client: TestClient) -> None:
    created = client.post("/api/vehicles", json=_create_payload()).json()
    vehicle_id = created["id"]

    updated = client.put(
        f"/api/vehicles/{vehicle_id}",
        json={"authorized": False, "department": "Security"},
    )
    assert updated.status_code == 200
    assert updated.json()["authorized"] is False
    assert updated.json()["department"] == "Security"

    deleted = client.delete(f"/api/vehicles/{vehicle_id}")
    assert deleted.status_code == 204

    missing = client.get(f"/api/vehicles/{vehicle_id}")
    assert missing.status_code == 404


def test_filter_authorized_status(client: TestClient) -> None:
    client.post("/api/vehicles", json=_create_payload(plateNumber="AA11BB1111", authorized=True))
    client.post(
        "/api/vehicles",
        json=_create_payload(plateNumber="CC22DD2222", ownerName="Bob", authorized=False),
    )

    authorized = client.get("/api/vehicles", params={"status": "authorized"})
    assert authorized.status_code == 200
    assert authorized.json()["total"] == 1
    assert authorized.json()["items"][0]["plateNumber"] == "AA11BB1111"

    unauthorized = client.get("/api/vehicles", params={"status": "unauthorized"})
    assert unauthorized.status_code == 200
    assert unauthorized.json()["total"] == 1
    assert unauthorized.json()["items"][0]["plateNumber"] == "CC22DD2222"


def test_search_vehicles(client: TestClient) -> None:
    client.post("/api/vehicles", json=_create_payload(plateNumber="MH12XY9999", ownerName="Carol"))
    client.post("/api/vehicles", json=_create_payload(plateNumber="DL01ZZ0001", ownerName="Dave"))

    result = client.get("/api/vehicles", params={"search": "Carol"})
    assert result.status_code == 200
    assert result.json()["total"] == 1
    assert result.json()["items"][0]["ownerName"] == "Carol"


def test_get_missing_vehicle(client: TestClient) -> None:
    response = client.get("/api/vehicles/99999")
    assert response.status_code == 404


def test_authorize_and_deauthorize_endpoints(client: TestClient) -> None:
    created = client.post(
        "/api/vehicles",
        json=_create_payload(plateNumber="KA05MG7788", authorized=False),
    ).json()
    vehicle_id = created["id"]
    assert created["authorized"] is False

    authorized = client.post(f"/api/vehicles/{vehicle_id}/authorize")
    assert authorized.status_code == 200
    assert authorized.json()["authorized"] is True

    revoked = client.post(f"/api/vehicles/{vehicle_id}/deauthorize")
    assert revoked.status_code == 200
    assert revoked.json()["authorized"] is False

    check = client.post("/api/vehicle/check", json={"plateNumber": "KA05MG7788"})
    assert check.status_code == 200
    assert check.json()["authorized"] is False
    assert check.json()["known"] is True
