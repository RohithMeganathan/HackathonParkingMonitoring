"""Vehicle authorization lookup service."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.vehicle import Vehicle
from app.repositories.vehicle_repository import VehicleRepository
from app.utils.plate import is_plausible_plate_number, normalize_plate_number, plates_are_ocr_variants, plates_likely_same_vehicle

logger = get_logger(__name__)


@dataclass(slots=True)
class AuthorizationResult:
    """Result of an authorized-vehicle lookup."""

    plate_number: str
    authorized: bool
    known: bool
    vehicle: Vehicle | None = None
    reason: str = ""

    def to_dict(self) -> dict:
        vehicle_payload = None
        if self.vehicle is not None:
            vehicle_payload = {
                "id": self.vehicle.id,
                "plate_number": self.vehicle.plate_number,
                "owner_name": self.vehicle.owner_name,
                "employee_id": self.vehicle.employee_id,
                "department": self.vehicle.department,
                "vehicle_type": self.vehicle.vehicle_type,
                "authorized": self.vehicle.authorized,
            }
        return {
            "plate_number": self.plate_number,
            "authorized": self.authorized,
            "known": self.known,
            "reason": self.reason,
            "vehicle": vehicle_payload,
        }


class AuthorizationService:
    """
    Decide whether a plate is authorized for reserved parking.

    Rules:
    - Normalize the plate first
    - Known + authorized=True  → authorized
    - Known + authorized=False → unauthorized
    - Unknown plate            → unauthorized
    """

    def __init__(self, db: Session) -> None:
        self.repo = VehicleRepository(db)

    def check_vehicle(self, plate_number: str) -> AuthorizationResult:
        normalized = normalize_plate_number(plate_number)
        if not normalized:
            result = AuthorizationResult(
                plate_number="",
                authorized=False,
                known=False,
                reason="Invalid or empty plate number",
            )
            logger.info("Authorization check failed: empty/invalid plate")
            return result

        vehicle = self.repo.get_by_plate(normalized)
        if vehicle is None:
            vehicle = self._match_authorized_ocr_variant(normalized)
            if vehicle is not None:
                logger.info(
                    "Authorization OCR variant match read=%s registered=%s owner=%s",
                    normalized,
                    vehicle.plate_number,
                    vehicle.owner_name,
                )
                normalized = vehicle.plate_number

        if vehicle is None:
            result = AuthorizationResult(
                plate_number=normalized,
                authorized=False,
                known=False,
                reason="Unknown plate — not in authorized vehicle registry",
            )
            logger.info("Authorization check plate=%s authorized=false known=false", normalized)
            return result

        if vehicle.authorized:
            result = AuthorizationResult(
                plate_number=normalized,
                authorized=True,
                known=True,
                vehicle=vehicle,
                reason="Vehicle is registered and authorized",
            )
        else:
            result = AuthorizationResult(
                plate_number=normalized,
                authorized=False,
                known=True,
                vehicle=vehicle,
                reason="Vehicle is registered but deauthorized",
            )

        logger.info(
            "Authorization check plate=%s authorized=%s known=true owner=%s",
            normalized,
            result.authorized,
            vehicle.owner_name,
        )
        return result

    def _match_authorized_ocr_variant(self, normalized: str) -> Vehicle | None:
        """
        Match a noisy OCR read to a registered authorized plate.

        Example: OCR reads TN50AK4647 but registry has TN50AK4747 → authorized.
        """
        if not is_plausible_plate_number(normalized):
            return None

        candidates, _ = self.repo.list(authorized=True, limit=500)
        for vehicle in candidates:
            if plates_are_ocr_variants(normalized, vehicle.plate_number):
                return vehicle
            if plates_likely_same_vehicle(normalized, vehicle.plate_number):
                return vehicle
        return None
