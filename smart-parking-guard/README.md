# Smart Parking Guard

## Introduction

Smart Parking Guard turns existing Wi-Fi/IP cameras into an intelligent, low-cost parking security system. Instead of buying dedicated parking hardware, organizations can reuse surveillance cameras they already own and add an AI pipeline that detects vehicles, reads license plates, checks authorization against a vehicle registry, and raises evidence-backed alerts when someone parks in a reserved zone without permission.

The project targets security teams and facility managers who need real-time visibility into reserved parking violations, repeat-offender tracking, and a mobile console for live monitoring and alert response.

### Key differentiators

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
├── backend/              # FastAPI + AI pipeline
├── mobile/               # React Native CLI app (TypeScript)
└── models/               # YOLO / plate model files (not committed)
```

Evidence images and demo camera assets are stored in the **`media_files` SQL table** as BLOBs — not on server disk and not in Azure.

## Software dependencies

| Component | Requirements |
|-----------|--------------|
| **Backend** | Python 3.11+ (3.11 recommended on Windows), pip, virtualenv |
| **Backend (SQL Server)** | Microsoft SQL Server, ODBC Driver 17 or 18 for SQL Server |
| **Backend (AI)** | PyTorch, Ultralytics YOLO, EasyOCR (installed via `requirements.txt`) |
| **Mobile** | Node.js 18+, npm, JDK 17, Android SDK 34 (Android) or Xcode 15 (iOS) |
| **Models** | `yolo11n.pt`, `license_plate.pt` in `models/` (see `models/README.md`) |

## Getting Started

### 1. Clone and prepare models

```bash
git clone <repository-url>
cd smart-parking-guard
```

Place AI model weights in `models/` (not committed to Git):

- `models/yolo11n.pt` — vehicle detection
- `models/license_plate.pt` — license plate detection

See [models/README.md](models/README.md) for download instructions.

### 2. Backend setup

```bash
cd backend

# Create virtual environment (Python 3.11 recommended on Windows)
py -3.11 -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

If OpenCV conflicts on Windows, install AI deps separately:

```bash
pip install torch==2.5.1 torchvision==0.20.1
pip install ultralytics==8.3.57 --no-deps
pip install matplotlib pillow requests scipy tqdm psutil py-cpuinfo pandas seaborn ultralytics-thop
```

Copy and edit environment file:

```bash
# Windows
copy .env.example .env

# macOS/Linux
# cp .env.example .env
```

### 3. Database and schema (SQL Server)

The backend uses **Microsoft SQL Server** only. Tables are auto-created on startup via SQLAlchemy (`init_db()`), or you can apply the schema manually in SSMS.

| Step | Action |
|------|--------|
| 1 | Open `backend/schema_mssql.sql` in SQL Server Management Studio (SSMS) and execute it |
| 2 | Set `DATABASE_URL` in `backend/.env` (see below) |

**Tables:** `users`, `media_files`, `vehicles`, `parking_zones`, `detections`, `alerts`

The `users` table stores operator login credentials (hashed passwords). On first startup the backend seeds a default admin from `ADMIN_EMAIL` / `ADMIN_PASSWORD` when no users exist.

The `media_files` table stores images/videos as BLOB columns. Detections and alerts reference media by ID (`image_media_id`, etc.).

Set in `backend/.env`:

```env
DATABASE_URL=mssql+pyodbc://sa:YOUR_PASSWORD@YOUR_SERVER/smart_parking_guard?driver=ODBC+Driver+17+for+SQL+Server&Encrypt=yes&TrustServerCertificate=yes
```

Replace `YOUR_PASSWORD` and `YOUR_SERVER` with your local values. Use `ODBC+Driver+18+for+SQL+Server` if Driver 17 is not installed.

### 4. Backend environment variables

Copy `backend/.env.example` to `backend/.env`. Key settings:

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_NAME` | Application name | `Smart Parking Guard` |
| `APP_ENV` | Environment | `development` |
| `DEBUG` | Debug mode | `true` |
| `API_PREFIX` | REST API prefix | `/api` |
| `DATABASE_URL` | SQL Server connection string (pyodbc) | See `.env.example` |
| `JWT_SECRET` | JWT signing secret | **Change before production** |
| `JWT_EXPIRE_MINUTES` | Token lifetime | `1440` |
| `ADMIN_EMAIL` | Default admin bootstrap email | `admin@smartparking.guard` |
| `ADMIN_PASSWORD` | Default admin bootstrap password | `admin123` |
| `CAMERA_TYPE` | Camera backend (`demo`, HTTP, RTSP, etc.) | `demo` |
| `YOLO_MODEL_PATH` | Vehicle model path | `../models/yolo11n.pt` |
| `LICENSE_PLATE_MODEL_PATH` | Plate model path | `../models/license_plate.pt` |
| `LIVE_MONITORING_ENABLED` | Enable live AI loop | `true` |

For demo mode (`CAMERA_TYPE=demo`), insert rows into `media_files` with `category='demo'` and `media_type='image'` or `'video'`.

Full list: [backend/.env.example](backend/.env.example)

### 5. Mobile app setup

```bash
cd mobile
npm install

# Windows
copy .env.example .env

# macOS/Linux
# cp .env.example .env
```

Edit `mobile/.env` to point at your backend:

| Variable | Android emulator | iOS simulator | Physical device |
|----------|------------------|---------------|-----------------|
| `API_BASE_URL` | `http://10.0.2.2:8080/api` | `http://localhost:8080/api` | `http://192.168.0.104:8080/api` |
| `WS_URL` | `ws://10.0.2.2:8080/ws/live` | `ws://localhost:8080/ws/live` | `ws://192.168.0.104:8080/ws/live` |

iOS only:

```bash
cd ios && pod install && cd ..
```

## Build and Test

### Run the backend

From `backend/` with the virtual environment activated:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

Listen on all interfaces so phones on Wi‑Fi can reach `http://192.168.0.104:8080`. API docs: http://127.0.0.1:8080/docs

Health check:

```bash
curl http://127.0.0.1:8080/health
```

Demo login (mobile app): `rohithm@smartparking.guard` / your `ADMIN_PASSWORD` from `.env`

### Run the mobile app (React Native)

Terminal 1 — keep the backend running (see above).

Terminal 2 — Metro bundler:

```bash
cd mobile
npm start
```

Terminal 3 — launch on a device/emulator:

```bash
cd mobile
npx react-native run-android
# or
npx react-native run-ios
```

Other mobile scripts:

```bash
npm run lint        # ESLint
npm run typecheck   # TypeScript check
npm test            # Jest unit tests
```

### Run backend tests

```bash
cd backend
pytest -q
```

Run a single test file:

```bash
pytest tests/test_health.py -q
```

## API reference

With the backend running, interactive API documentation is available at:

- Swagger UI: http://127.0.0.1:8011/docs
- ReDoc: http://127.0.0.1:8011/redoc

Main endpoints:

| Area | Path |
|------|------|
| Health | `GET /health` |
| Auth | `POST /api/auth/login` |
| Vehicles | `/api/vehicles` |
| Alerts | `/api/alerts` |
| Dashboard | `/api/dashboard/summary` |
| Live monitoring | `/api/live/*` |
| WebSocket feed | `WS /ws/live?token=<jwt>` |
| Evidence media | `/api/evidence/media/*` |

See [backend/README.md](backend/README.md) for phase-by-phase API details.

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

## Further reading

- [backend/README.md](backend/README.md) — backend phases and API scope
- [mobile/README.md](mobile/README.md) — mobile architecture and backend integration
- [models/README.md](models/README.md) — AI model setup
