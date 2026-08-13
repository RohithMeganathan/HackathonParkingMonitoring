"""Reserved parking zone geometry tests."""

from app.ai.types import VehicleDetection
from app.services.parking_zone_service import ParkingZoneService


SQUARE = [[100, 100], [500, 100], [500, 400], [100, 400]]


def test_point_inside_polygon() -> None:
    service = ParkingZoneService()
    assert service.is_point_inside_polygon((300, 250), SQUARE) is True
    assert service.is_vehicle_inside_zone((300, 250), SQUARE) is True


def test_point_outside_polygon() -> None:
    service = ParkingZoneService()
    assert service.is_point_inside_polygon((50, 50), SQUARE) is False
    assert service.is_point_inside_polygon((600, 250), SQUARE) is False


def test_edge_and_invalid_polygon() -> None:
    service = ParkingZoneService()
    assert service.is_point_inside_polygon((100, 100), [[0, 0], [1, 1]]) is False
    assert service.is_point_inside_polygon((0, 0), []) is False


def test_filter_vehicles_in_zones() -> None:
    class FakeZone:
        def __init__(self, zone_id: int, name: str, coordinates, active: bool = True):
            self.id = zone_id
            self.name = name
            self.coordinates = coordinates
            self.active = active

    vehicles = [
        VehicleDetection(class_name="car", confidence=0.9, bbox=(250, 200, 350, 300)),  # center in
        VehicleDetection(class_name="truck", confidence=0.8, bbox=(10, 10, 40, 40)),  # center out
    ]
    zones = [FakeZone(1, "Reserved Parking", SQUARE)]
    inside, details = ParkingZoneService().filter_vehicles_in_zones(vehicles, zones)  # type: ignore[arg-type]
    assert len(inside) == 1
    assert inside[0].class_name == "car"
    assert details[0]["inside"] is True
    assert details[1]["inside"] is False


def test_no_zones_allows_all() -> None:
    vehicles = [
        VehicleDetection(class_name="car", confidence=0.9, bbox=(0, 0, 10, 10)),
    ]
    inside, details = ParkingZoneService().filter_vehicles_in_zones(vehicles, [])
    assert inside == vehicles
    assert details[0]["inside"] is True
