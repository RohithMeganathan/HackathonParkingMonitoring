# Smart Parking Guard
## Supporting Documentation — Team RDX

**Version:** 2.0 · **Hackathon 2026**  
**Team:** RDX  
**One-line pitch:** Turn any Android phone into an AI parking guard — detect vehicles, read plates, alert security instantly.

---

## Quick reference for judges

| Item | Detail |
|------|--------|
| Problem | Unauthorized parking, manual monitoring, expensive CCTV |
| Solution | AI pipeline: YOLO + OCR + mobile alerts |
| Innovation | Reuse IP Webcam, Indian plate support, multi-frame consensus |
| Demo | Live IP Webcam → mobile alert in ~15 seconds |
| Status | Working prototype, 29 tests passing |

**See also:** [HACKATHON_SUBMISSION.md](HACKATHON_SUBMISSION.md) · [PRESENTATION_RDX.md](PRESENTATION_RDX.md)

---

## Table of contents

1. [Executive summary](#1-executive-summary)
2. [Problem statement](#2-problem-statement)
3. [Proposed solution](#3-proposed-solution)
4. [System architecture](#4-system-architecture)
5. [Technology stack](#5-technology-stack)
6. [AI pipeline](#6-ai-pipeline)
7. [Database design](#7-database-design)
8. [API overview](#8-api-overview)
9. [Mobile application](#9-mobile-application)
10. [Installation guide](#10-installation-guide)
11. [Configuration reference](#11-configuration-reference)
12. [Testing](#12-testing)
13. [Security considerations](#13-security-considerations)
14. [Limitations and future work](#14-limitations-and-future-work)
15. [Team RDX](#15-team-rdx)

---

## 1. Executive summary

**Smart Parking Guard** is an AI-powered parking security system developed by **Team RDX**. It reuses existing Wi-Fi or IP cameras (including an Android phone running IP Webcam) to automatically detect vehicles, read license plates, compare them against an authorized vehicle registry, and alert security personnel in real time via a React Native mobile app.

The system reduces manual monitoring effort, prevents unauthorized parking in reserved areas, and maintains an evidence trail (frame snapshots) for every detection.

---

## 2. Problem statement

Organizations with parking areas face recurring challenges:

- **Manual monitoring** does not scale across multiple cameras or shifts.
- **Unauthorized vehicles** occupy reserved or private parking spots.
- **Delayed response** increases risk of disputes and security incidents.
- **New CCTV deployments** are costly when existing cameras or phones could be reused.

There is a need for an affordable, automated system that integrates with existing camera infrastructure and delivers instant mobile alerts.

---

## 3. Proposed solution

Smart Parking Guard provides:

| Capability | Description |
|------------|-------------|
| Vehicle detection | YOLO11 identifies cars, motorcycles, buses, trucks |
| Plate detection | Dedicated YOLO model locates license plates inside vehicle boxes |
| OCR | EasyOCR reads plate text with multi-pass preprocessing |
| Authorization | Plates matched against SQL Server `vehicles` table |
| Alerts | Unauthorized detections create mobile incidents with photos |
| Live monitoring | WebSocket pushes frame updates and detection events |
| Evidence | Full frames and crops stored in `media_files` |

---

## 4. System architecture

### 4.1 Components

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                              │
│  React Native Mobile App (Android / iOS)                        │
│  • Dashboard  • Live Monitor  • Alerts  • Vehicles  • Settings  │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST + WebSocket (JWT)
┌────────────────────────────▼────────────────────────────────────┐
│                      APPLICATION LAYER                           │
│  FastAPI Backend (port 8080)                                    │
│  ┌─────────────┐ ┌──────────────┐ ┌─────────────────────────┐ │
│  │ Camera Mgr  │ │ AI Services  │ │ Business Services       │ │
│  │ HTTP/Demo   │ │ YOLO + OCR   │ │ Auth, Alerts, Evidence  │ │
│  └─────────────┘ └──────────────┘ └─────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                        DATA LAYER                                │
│  Microsoft SQL Server — smart_parking_guard                     │
│  users | vehicles | detections | alerts | media_files             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      CAMERA LAYER                                │
│  IP Webcam (Android) → HTTP snapshot /shot.jpg                  │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Data flow

1. Live worker captures a frame every `LIVE_INTERVAL_SECONDS` (default 5s).
2. Vehicle YOLO returns bounding boxes above confidence threshold.
3. Plate YOLO searches ROIs inside the primary (highest-confidence) vehicle.
4. If no plate found, heuristic rear-center band OCR is attempted.
5. OCR output is normalized and validated as a plausible Indian plate.
6. Three stable reads (with OCR variant grouping) are required before alerting.
7. `AuthorizationService` checks the plate against registered vehicles.
8. Unauthorized: evidence saved, detection row created, alert issued or refreshed.
9. WebSocket broadcasts `vehicle_detected` / `unauthorized_vehicle` events.

---

## 5. Technology stack

| Component | Technology | Version / notes |
|-----------|------------|-----------------|
| Language | Python | 3.11 |
| API framework | FastAPI | Async REST + WebSocket |
| Server | Uvicorn | `--host 0.0.0.0 --port 8080` |
| ORM | SQLAlchemy | MSSQL via pyodbc |
| Database | SQL Server | `smart_parking_guard` |
| Vehicle AI | Ultralytics YOLO | `yolo11n.pt` |
| Plate AI | Ultralytics YOLO | `license_plate.pt` |
| OCR | EasyOCR | English, allowlist A–Z 0–9 |
| Image processing | OpenCV | Preprocess, crop, encode |
| Mobile | React Native | TypeScript |
| Navigation | React Navigation | Tabs + stack |
| Auth | JWT + bcrypt | Seeded admin user |
| Camera | IP Webcam | Android HTTP snapshots |

---

## 6. AI pipeline

### 6.1 Vehicle detection

- Model: `models/yolo11n.pt`
- Classes: car, motorcycle, bus, truck
- Inference confidence: 0.20 (internal)
- Application threshold: `VEHICLE_CONFIDENCE_THRESHOLD` (default 0.40)

### 6.2 License plate detection

- Model: `models/license_plate.pt`
- Searches tight ROIs inside vehicle bounding box
- Motorcycle / large boxes: rear lower-center bands
- Inference confidence: 0.15 (internal)

### 6.3 OCR

- Engine: EasyOCR
- Preprocessing: upscale (min 520px width), grayscale, bilateral filter, CLAHE, sharpen
- Multi-pass: base, Otsu, adaptive threshold, inverted — vote on result
- Indian plate repair: handles scrambled reads, state code validation
- Consensus: 3 stable frame reads before creating alert

### 6.4 Plate validation

Valid format example: `TN50AK4747` → display `TN 50 AK 4747`

Rejected examples:
- Too short / partial reads
- Invalid state codes
- Non-Indian format garbage

### 6.5 Alert deduplication

- One open incident per plate (active / acknowledged)
- OCR variants (e.g. TN47AK4750 vs TN50AK4747) merged as same vehicle
- Post-resolve cooldown prevents immediate re-alert

---

## 7. Database design

Schema file: `backend/schema_mssql.sql`

### 7.1 Core tables

**users**
- Security admin accounts (email, hashed password)

**vehicles**
- `plate_number` (normalized, unique)
- `owner_name`, `vehicle_type`, `is_authorized`

**detections**
- AI event: plate, confidences, bounding boxes, media FKs, timestamp

**alerts**
- Incident linked to detection
- Status: `active` | `acknowledged` | `resolved` | `duplicate`
- `sighting_count`, `last_seen_at`

**media_files**
- JPEG evidence stored as VARBINARY
- Categories: `evidence`, `live`, `demo`

---

## 8. API overview

Base URL: `http://<server>:8080/api`

| Area | Endpoints |
|------|-----------|
| Health | `GET /health` |
| Auth | `POST /api/auth/login` |
| Vehicles | `GET/POST/PUT/DELETE /api/vehicles` |
| Alerts | `GET /api/alerts`, acknowledge, resolve |
| Dashboard | `GET /api/dashboard/summary` |
| Live | `GET /api/live/status`, `POST /api/live/process` |
| AI | `/api/ai/vehicles/*`, `/api/ai/plates/*`, `/api/ai/ocr/*` |
| Evidence | `GET /api/evidence/media/{id}` |
| Settings | `GET/PUT /api/settings` |
| WebSocket | `WS /ws/live?token=<jwt>` |

Interactive docs: `http://<server>:8080/docs`

### WebSocket events

| Event | When |
|-------|------|
| `frame_update` | New live snapshot available |
| `vehicle_detected` | Vehicle seen (authorized or unknown) |
| `unauthorized_vehicle` | New unauthorized alert |
| `alert_updated` | Sighting refresh for existing incident |
| `camera_status` | Camera online / offline |

---

## 9. Mobile application

### 9.1 Screens

| Screen | Function |
|--------|----------|
| Login | JWT authentication |
| Dashboard | Stats, quick overview |
| Live Monitor | Camera image, detection overlay, WebSocket |
| Alerts | Filter: All / Active / Acked / Resolved |
| Alert Details | Plate, photo, confidence, acknowledge / resolve |
| Vehicles | Registered vehicle list |
| Vehicle Registration | Add authorized plate |
| Settings | Thresholds, cooldown, live interval |

### 9.2 Configuration

File: `mobile/.env`

```env
API_BASE_URL=http://<PC_LAN_IP>:8080/api
WS_URL=ws://<PC_LAN_IP>:8080/ws/live
```

Use the **PC IP** for API — not the camera phone IP.

---

## 10. Installation guide

### 10.1 Prerequisites

- Windows PC with Python 3.11, Node.js 18+, SQL Server
- Android phone with IP Webcam app
- PC and phone on same Wi-Fi
- YOLO models in `models/` folder

### 10.2 Database

1. Open SSMS → run `backend/schema_mssql.sql`
2. Confirm database `smart_parking_guard` exists

### 10.3 Backend

```powershell
cd smart-parking-guard\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — DATABASE_URL, camera, admin credentials
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

### 10.4 Mobile

```powershell
cd smart-parking-guard\mobile
npm install
copy .env.example .env
# Edit .env — PC LAN IP
npx react-native run-android
```

### 10.5 Camera (IP Webcam)

1. Install IP Webcam on Android phone
2. Set login credentials matching `backend/.env`
3. Start server → note phone IP (e.g. `192.168.0.104`)
4. Set `CAMERA_URL=http://192.168.0.104:8080/video`

Full details: [../README.md](../README.md)

---

## 11. Configuration reference

### Backend `.env` (key settings)

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | — | SQL Server connection string |
| `CAMERA_TYPE` | `http` | `http`, `demo`, or `rtsp` |
| `CAMERA_URL` | — | IP Webcam stream URL |
| `YOLO_MODEL_PATH` | `../models/yolo11n.pt` | Vehicle model |
| `LICENSE_PLATE_MODEL_PATH` | `../models/license_plate.pt` | Plate model |
| `VEHICLE_CONFIDENCE_THRESHOLD` | 0.40 | Min vehicle score |
| `OCR_CONFIDENCE_THRESHOLD` | 0.50 | Min OCR score |
| `LICENSE_PLATE_CONFIDENCE_THRESHOLD` | 0.20 | Min plate YOLO score |
| `LIVE_INTERVAL_SECONDS` | 5 | Scan interval |
| `DETECTION_COOLDOWN_SECONDS` | 60 | Post-resolve cooldown |
| `LIVE_MONITORING_ENABLED` | true | Background live worker |

### Camera tips for best OCR

1. Use **rear view** of vehicle — plate on rear fender
2. Mount phone on **tripod** — reduce shake blur
3. Resolution **1280×720** or higher in IP Webcam
4. Good lighting, avoid glare
5. Plate should fill a reasonable portion of the frame

---

## 12. Testing

### Automated tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

Key test modules:
- `test_plate.py` — normalization, Indian repair, OCR consensus
- `test_alerts.py` — cooldown, duplicate collapse
- `test_live_monitoring.py` — geometry, API structure
- `test_ocr_heuristic.py` — plate ROI bands

### Manual test images

Folder: `test-images/`

| File | Expected |
|------|----------|
| `01_motorcycle_rear_tn50ak4747.jpg` | TN 50 AK 4747 |
| `02_car_rear_ka01ab1234.jpg` | KA 01 AB 1234 |
| `03_plate_closeup_tn50ak4747.jpg` | TN50AK4747 |
| `04_motorcycle_side_no_plate.jpg` | No alert |

Generate: `python scripts/generate_test_images.py`

---

## 13. Security considerations

- JWT tokens required for API and WebSocket
- Passwords hashed with bcrypt
- Camera credentials stored in backend `.env` only
- SQL credentials not exposed to mobile client
- Evidence images served through authenticated API
- Admin user seeded only when `users` table is empty

**Production recommendations:** HTTPS, rotate JWT secret, restrict API to VPN, encrypt SQL connection, use secrets manager.

---

## 14. Limitations and future work

### Current limitations

- Single camera per backend instance
- OCR accuracy drops with blur, side angles, and front-only views
- Indian plate format only
- No native push notifications (WebSocket only while app open)
- Inference latency ~2–4s per frame on CPU

### Planned enhancements

- Fine-tuned ANPR for Indian plates
- Multi-camera routing
- FCM push notifications
- Web admin dashboard
- Parking duration and entry/exit logs
- Cloud / edge deployment

---

## 15. Team RDX

| Item | Detail |
|------|--------|
| Team name | **RDX** |
| Project | Smart Parking Guard |
| Category | AI + Computer Vision + Mobile Security |
| Deliverables | FastAPI backend, React Native app, SQL Server DB, live demo |

### Repository structure

```
smart-parking-guard/
├── backend/          FastAPI + AI pipeline
├── mobile/           React Native app
├── models/           YOLO weights (not in Git)
├── test-images/      Sample plates for testing
├── scripts/          Test image generators
├── docs/             Presentation + this document
└── README.md         Setup guide
```

---

## Appendix A — Glossary

| Term | Definition |
|------|------------|
| ANPR | Automatic Number Plate Recognition |
| ROI | Region of Interest (plate search area) |
| YOLO | You Only Look Once — object detection model |
| OCR | Optical Character Recognition |
| JWT | JSON Web Token for API auth |
| Consensus | Multiple frame agreement before alert |

## Appendix B — References

- Ultralytics YOLO: https://docs.ultralytics.com/
- EasyOCR: https://github.com/JaidedAI/EasyOCR
- FastAPI: https://fastapi.tiangolo.com/
- React Native: https://reactnative.dev/
- IP Webcam: Android app by Pavel Khlebovich

---

*Document prepared by Team RDX for Smart Parking Guard — Hackathon 2026*
