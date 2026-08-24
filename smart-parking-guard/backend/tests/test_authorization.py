"""Authorization service and API tests."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.authorization_service import AuthorizationService


def _register(client: TestClient, plate: str, *, authorized: bool = True, owner: str = "Ada") -> dict:
    response = client.post(
        "/api/vehicles",
        json={
            "plateNumber": plate,
            "ownerName": owner,
            "employeeId": "E1",
            "department": "Security",
            "vehicleType": "car",
            "authorized": authorized,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_check_authorized_vehicle(client: TestClient) -> None:
    _register(client, "tn 01 ab 1234", authorized=True)
    response = client.post("/api/vehicle/check", json={"plateNumber": "TN 01 AB 1234"})
    assert response.status_code == 200
    body = response.json()
    assert body["authorized"] is True
    assert body["known"] is True
    assert body["plateNumber"] == "TN01AB1234"
    assert body["vehicle"]["ownerName"] == "Ada"


def test_check_unknown_plate(client: TestClient) -> None:
    response = client.post("/api/vehicle/check", json={"plateNumber": "ZZ99ZZ9999"})
    assert response.status_code == 200
    body = response.json()
    assert body["authorized"] is False
    assert body["known"] is False
    assert body["vehicle"] is None


def test_check_deauthorized_vehicle(client: TestClient) -> None:
    _register(client, "KA05MG7788", authorized=False, owner="Bob")
    response = client.post("/api/vehicle/check", json={"plateNumber": "KA05MG7788"})
    assert response.status_code == 200
    body = response.json()
    assert body["authorized"] is False
    assert body["known"] is True
    assert body["vehicle"]["ownerName"] == "Bob"


def test_check_authorized_ocr_variant_one_digit_off(client: TestClient) -> None:
    """OCR misread tail digit should still match registered authorized plate."""
    _register(client, "TN50AK4747", authorized=True, owner="Rohith")
    response = client.post("/api/vehicle/check", json={"plateNumber": "TN50AK4647"})
    assert response.status_code == 200
    body = response.json()
    assert body["authorized"] is True
    assert body["known"] is True
    assert body["plateNumber"] == "TN50AK4747"
    assert body["vehicle"]["ownerName"] == "Rohith"


def test_authorization_service_direct(db_session: Session, client: TestClient) -> None:
    _register(client, "MH12XY9999", authorized=True)
    result = AuthorizationService(db_session).check_vehicle("mh 12 xy 9999")
    assert result.authorized is True
    assert result.plate_number == "MH12XY9999"
    assert result.vehicle is not None
