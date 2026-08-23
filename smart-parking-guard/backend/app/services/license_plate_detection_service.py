"""Service that runs license-plate detection on camera frames / vehicle ROIs."""

from __future__ import annotations

import base64

import cv2
import numpy as np
from fastapi import HTTPException, status

from app.ai.errors import ModelNotAvailableError
from app.ai.manager import license_plate_detector_manager, vehicle_detector_manager
from app.ai.types import PlateDetection, VehicleDetection
from app.camera.manager import camera_manager
from app.core.logging import get_logger
from app.models.parking_zone import ParkingZone
from app.services.parking_zone_service import ParkingZoneService
from app.utils.plate_roi import plate_search_rois

logger = get_logger(__name__)


class LicensePlateDetectionService:
    """Application service for on-demand license-plate detection."""

    def detect_latest_frame(
        self,
        *,
        use_vehicle_rois: bool = True,
        include_annotated: bool = True,
        zones: list[ParkingZone] | None = None,
        enforce_zones: bool = False,
    ) -> dict:
        frame = self._latest_frame()
        return self.detect_frame(
            frame,
            use_vehicle_rois=use_vehicle_rois,
            include_annotated=include_annotated,
            zones=zones,
            enforce_zones=enforce_zones,
        )

    def detect_frame(
        self,
        frame: np.ndarray,
        *,
        use_vehicle_rois: bool = True,
        include_annotated: bool = True,
        zones: list[ParkingZone] | None = None,
        enforce_zones: bool = False,
    ) -> dict:
        try:
            plate_detector = license_plate_detector_manager.get_ready_detector()
        except ModelNotAvailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        all_vehicles: list[VehicleDetection] = []
        vehicles: list[VehicleDetection] = []
        plates: list[PlateDetection] = []
        zone_membership: list[dict] = []
        zone_service = ParkingZoneService()

        if use_vehicle_rois:
            try:
                vehicle_detector = vehicle_detector_manager.get_ready_detector()
                all_vehicles = vehicle_detector.detect(frame)
            except ModelNotAvailableError:
                logger.warning(
                    "Vehicle detector unavailable — falling back to full-frame plate detection"
                )
                all_vehicles = []

            if enforce_zones and zones is not None:
                vehicles, zone_membership = zone_service.filter_vehicles_in_zones(
                    all_vehicles, zones
                )
            else:
                vehicles = all_vehicles
                zone_membership = []

            if vehicles:
                fh, fw = frame.shape[:2]
                for vehicle in vehicles:
                    for roi in plate_search_rois(
                        vehicle.bbox, fw, fh, vehicle_type=vehicle.class_name
                    ):
                        rx1, ry1, rx2, ry2 = roi
                        crop = frame[ry1:ry2, rx1:rx2]
                        for det in plate_detector.detect(crop):
                            lx1, ly1, lx2, ly2 = det.bbox
                            plates.append(
                                PlateDetection(
                                    confidence=det.confidence,
                                    bbox=(lx1 + rx1, ly1 + ry1, lx2 + rx1, ly2 + ry1),
                                    class_name=det.class_name,
                                )
                            )
            elif not all_vehicles:
                # No vehicles at all — optional full-frame search only when zones not enforced
                # or no zones configured.
                if not enforce_zones or not zones:
                    plates = plate_detector.detect(frame)
            # If vehicles exist but none are in-zone, skip plate detection intentionally.
        else:
            plates = plate_detector.detect(frame)

        plates = self._nms(plates, iou_threshold=0.5)

        payload: dict = {
            "count": len(plates),
            "detections": [self._to_api(p) for p in plates],
            "vehicle_count": len(all_vehicles),
            "vehicles_in_zone": len(vehicles),
            "used_vehicle_rois": bool(use_vehicle_rois and vehicles),
            "zones_enforced": bool(enforce_zones and zones is not None),
            "active_zone_count": len(zones or []),
            "zone_membership": zone_membership,
            "frame_width": int(frame.shape[1]),
            "frame_height": int(frame.shape[0]),
            "model_ready": True,
        }

        if include_annotated:
            annotated = self._annotate(frame, plates, all_vehicles, vehicles, zones or [])
            ok, encoded = cv2.imencode(".jpg", annotated)
            if ok:
                payload["annotated_image_base64"] = base64.b64encode(encoded.tobytes()).decode(
                    "ascii"
                )
        return payload

    def _latest_frame(self) -> np.ndarray:
        camera = camera_manager.camera
        if camera is None or not camera.is_available():
            camera_manager.test_connection()
            camera = camera_manager.camera
        if camera is None or not camera.is_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Camera unavailable — cannot run license-plate detection",
            )
        frame = camera.get_frame()
        if frame is None:
            frame = camera.get_latest_frame()
        if frame is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No camera frame available for plate detection",
            )
        return frame

    @staticmethod
    def _to_api(detection: PlateDetection) -> dict:
        x1, y1, x2, y2 = detection.bbox
        cx, cy = detection.center
        return {
            "class_name": detection.class_name,
            "confidence": detection.confidence,
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            "center": {"x": cx, "y": cy},
        }

    @staticmethod
    def _annotate(
        frame: np.ndarray,
        plates: list[PlateDetection],
        all_vehicles: list[VehicleDetection],
        in_zone_vehicles: list[VehicleDetection],
        zones: list[ParkingZone],
    ) -> np.ndarray:
        annotated = frame.copy()
        in_zone_ids = {id(v) for v in in_zone_vehicles}

        for zone in zones:
            pts = np.array(zone.coordinates, dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(annotated, [pts], isClosed=True, color=(255, 180, 0), thickness=2)

        for vehicle in all_vehicles:
            x1, y1, x2, y2 = vehicle.bbox
            color = (0, 200, 255) if id(vehicle) in in_zone_ids else (80, 80, 80)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            cx, cy = vehicle.center
            cv2.circle(annotated, (int(cx), int(cy)), 4, color, -1)

        for plate in plates:
            x1, y1, x2, y2 = plate.bbox
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
            label = f"plate {plate.confidence:.2f}"
            cv2.putText(
                annotated,
                label,
                (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
            )
        return annotated

    @staticmethod
    def _nms(detections: list[PlateDetection], *, iou_threshold: float) -> list[PlateDetection]:
        if len(detections) <= 1:
            return detections
        ordered = sorted(detections, key=lambda d: d.confidence, reverse=True)
        kept: list[PlateDetection] = []
        for candidate in ordered:
            if all(
                LicensePlateDetectionService._iou(candidate.bbox, k.bbox) < iou_threshold
                for k in kept
            ):
                kept.append(candidate)
        return kept

    @staticmethod
    def _iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
        ax1, ay1, ax2, ay2 = a
        bx1, by1, bx2, by2 = b
        inter_x1, inter_y1 = max(ax1, bx1), max(ay1, by1)
        inter_x2, inter_y2 = min(ax2, bx2), min(ay2, by2)
        iw, ih = max(0, inter_x2 - inter_x1), max(0, inter_y2 - inter_y1)
        inter = iw * ih
        if inter == 0:
            return 0.0
        area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
        area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
        union = area_a + area_b - inter
        return inter / union if union else 0.0
