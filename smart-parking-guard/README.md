# Smart Parking Guard

Turn existing Wi-Fi/IP cameras into an intelligent, low-cost parking security system.

## Key differentiators

- Camera independent (ESP32-CAM, HTTP, RTSP, Tapo, Hikvision, Dahua, Demo)
- Reserved-zone intelligence
- Automatic license plate recognition
- Authorization verification
- Evidence-based alerts
- Repeat-offender detection
- Real-time mobile monitoring

## Project structure

```
smart-parking-guard/
├── backend/          # FastAPI + AI pipeline
├── mobile/           # React Native CLI app (see note below)
├── models/           # YOLO / plate model files (not committed)
├── demo/             # Demo images & videos
└── storage/          # Evidence captures
```

### Mobile app note

An existing React Native CLI app lives at:

`D:\Hackton\App\SmartParkingGuard\SmartParkingGuard`

Phase 12+ will wire that app to this backend. The `mobile/` folder here holds the target layout and sync notes.

## Phase status

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Structure, FastAPI, DB, config, health | Complete |
| 2 | Vehicle/Detection models, Vehicle CRUD | Complete |
| 3 | CameraService, Demo/IP cameras | Complete |
| 4 | YOLO vehicle detection | Complete |
| 5 | License plate detection | Complete |
| 6 | EasyOCR plate reading | Complete |
| 7 | Reserved parking zone detection | Complete |
| 8 | Authorization logic | Complete |
| 9 | Evidence storage | Complete |
| 10 | Alerts + cooldown | Complete |
| 11 | WebSocket live feed | Complete |
| 12 | Mobile wire-up (JWT auth, dashboard stub, env) | Complete |
| 13 | Dashboard (stats, repeat offenders, history, media) | Complete |
| 14 | Live Monitoring (AI loop, WS overlays, mobile feed) | Complete |
| 15 | Alerts (banner, filters, ack/resolve, alertId WS) | Complete |
| 16 | Vehicle Management (CRUD, authorize/deauthorize) | Complete |
| 17 | Settings (runtime config, camera, thresholds) | Complete |
| 18–20 | Remaining phases | Pending |

## Quick start (Phase 1)

```bash
cd backend

# Prefer Python 3.11+ (3.11 recommended on Windows for wheel support)
py -3.11 -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # or: cp .env.example .env

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Tests:

```bash
cd backend
pytest -q
```
