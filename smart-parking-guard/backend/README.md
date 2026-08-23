# Smart Parking Guard — Backend

FastAPI backend for camera-independent AI parking security.

## Phase 1 scope

- Project package layout
- Settings via environment variables
- SQLAlchemy database engine/session
- Structured logging
- `GET /health` endpoint
- Basic tests

## Phase 2 scope

- `Vehicle` and `Detection` SQLAlchemy models
- Plate normalization helper
- Vehicle repository + service
- Vehicle CRUD under `/api/vehicles`
- API/database tests

## Phase 3 scope

- Abstract `CameraService`
- `DemoCameraService` (reads demo images/videos from `media_files` where category='demo')
- `IPCameraService` (HTTP/RTSP)
- Camera factory + manager
- `GET /api/camera/status`, `POST /api/camera/test`

## Phase 4 scope

- Ultralytics YOLO `VehicleDetector`
- Classes: car, motorcycle, bus, truck
- `GET /api/ai/vehicles/status`
- `POST /api/ai/vehicles/detect` (latest camera frame)
- Real inference only (no fake boxes)

## Phase 5 scope

- Dedicated `LicensePlateDetector` (separate from vehicle YOLO)
- Requires `models/license_plate.pt`
- ROI search inside vehicle boxes when available
- `GET /api/ai/plates/status`
- `POST /api/ai/plates/detect`
- Clear 503 + instructions if model missing (never fakes plates)

## Phase 6 scope

- `OCRService.read_plate()` with EasyOCR (English)
- Preprocess: resize, grayscale, denoise, CLAHE, sharpen
- Plate normalization (`tn 01 ab 1234` → `TN01AB1234`)
- `GET /api/ai/ocr/status`
- `POST /api/ai/ocr/read` (camera frame)
- `POST /api/ai/ocr/read-image` (upload)
- Lazy EasyOCR load on first use

## Phase 7 scope

- `ParkingZone` model (polygon coordinates)
- `ParkingZoneService.is_vehicle_inside_zone()`
- CRUD: `/api/parking-zones`
- Plate/OCR pipeline only processes vehicles whose center is inside an active zone

## Phase 8 scope

- `AuthorizationService.check_vehicle(plate_number)`
- Known+authorized → authorized; unknown/deauthorized → unauthorized
- `POST /api/vehicle/check`

## Phase 9 scope

- `EvidenceService` saves full frame / vehicle crop / plate crop into `media_files` (SQL BLOB)
- Detection rows store `image_media_id` / `vehicle_media_id` / `plate_media_id` foreign keys
- `POST /api/evidence/capture`, `GET /api/detections`
- `GET /api/evidence/media/{media_id}` streams JPEG bytes from `media_files`

## Phase 10 scope

- `Alert` model + `CooldownService` / `CooldownService`
- Cooldown via `DETECTION_COOLDOWN_SECONDS` (default 60)
- Unauthorized pipeline: auth → evidence → detection → alert
- `GET /api/alerts`, acknowledge, resolve, `POST /api/alerts/process-unauthorized`

## Phase 11 scope

- `/ws/live` multi-client WebSocket hub
- Events: vehicle_detected, authorized_vehicle, unauthorized_vehicle,
  camera_status, system_status, alert_status_changed
- Unauthorized alerts broadcast immediately

## Setup

```bash
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

If `opencv-python` conflicts with `opencv-python-headless` on Windows:

```bash
pip install torch==2.5.1 torchvision==0.20.1
pip install ultralytics==8.3.57 --no-deps
pip install matplotlib pillow requests scipy tqdm psutil py-cpuinfo pandas seaborn ultralytics-thop
```

```bash
copy .env.example .env
```

## Run

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open docs: http://127.0.0.1:8000/docs

## Test

```bash
pytest -q
```
