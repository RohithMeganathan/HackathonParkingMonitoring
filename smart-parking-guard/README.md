# Smart Parking Guard

Reuse existing Wi-Fi/IP cameras for parking security: detect vehicles, read plates, check the vehicle registry, and alert on unauthorized parking.

There is **no separate web frontend**. The stack is:

| Piece | Folder | What it is |
|--------|--------|------------|
| Backend | `backend/` | FastAPI API + AI pipeline (port **8080**) |
| Database | SQL Server | Database name `smart_parking_guard` |
| Mobile | `mobile/` | React Native app (Android / iOS) |
| Models | `models/` | YOLO weights (not in Git) |

---

## What you need installed

**Database**

- Microsoft SQL Server
- SQL Server Management Studio (SSMS)
- ODBC Driver 17 **or** 18 for SQL Server

**Backend**

- Python 3.11
- pip / venv

**Mobile**

- Node.js 18+
- JDK 17
- Android Studio + Android SDK (emulator or phone)
- Xcode 15+ only if you build iOS

**Redmi camera (IP Webcam)** — install on the phone, not on the PC

- Android app **IP Webcam** by Pavel Khlebovich (Play Store)
- Phone and PC on the **same Wi-Fi**
- No extra Windows install is required for the webcam (the backend already uses HTTP snapshots)

**AI models** (place these files yourself)

- `models/yolo11n.pt` — vehicle detection
- `models/license_plate.pt` — plate detection

Download steps: [models/README.md](models/README.md)

---

## 1. Database (SQL script)

**Script file:** `smart-parking-guard/backend/schema_mssql.sql`

**Do you need to run it?** Yes, once, on a new machine. It creates the database `smart_parking_guard` and the tables. You run it in **SSMS**, not in the terminal and not as a Python script.

How to run it:

1. Open **SQL Server Management Studio (SSMS)** and connect to your SQL Server.
2. File → Open → File → select `backend/schema_mssql.sql`.
3. Click **Execute** (or press F5).
4. Refresh Object Explorer and confirm the database **`smart_parking_guard`** exists.

Tables created: `users`, `media_files`, `vehicles`, `parking_zones`, `detections`, `alerts`.

If you already ran this once and the database exists, **do not run it again** unless you are setting up a new SQL Server.

**SQL login** (example: `sa`) goes only in `backend/.env` as `DATABASE_URL`, not in the mobile app. If the SQL password contains `@`, write it as `%40` in that URL.

---

## 2. Backend

On **Windows** (PowerShell), from the `backend` folder. Do **not** type only `.venv` — that is a folder name, not a command.

If `.venv` does not exist yet:

```powershell
cd D:\Hackton\HacktonCode\smart-parking-guard\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

If `.venv` already exists, only activate it:

```powershell
cd D:\Hackton\HacktonCode\smart-parking-guard\backend
.\.venv\Scripts\Activate.ps1
```

The prompt should show `(.venv)` at the start of the line. Then start the API with `uvicorn` (below).

If PowerShell blocks activation (`cannot be loaded because running scripts is disabled`), run once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Skip `source .venv/bin/activate` — that is Mac/Linux only.

If `backend/.venv` and `pip install` already succeeded, **do not** create the venv or reinstall Python packages again. If `mobile/node_modules` already exists, **do not** run `npm install` again. If `models/yolo11n.pt` and `models/license_plate.pt` are already there, **do not** download models again.

### File: `backend/.env` — yes, you need this

Git does not include `.env`. You must copy `.env.example` to `.env` (the `copy` command above) and then edit `backend/.env`. Without that file the backend will not know the SQL password, admin login, or model paths.

Edit these first:

```env
# SQL Server — replace YOUR_PASSWORD and YOUR_SERVER (host name or LAN IP)
DATABASE_URL=mssql+pyodbc://sa:YOUR_PASSWORD@YOUR_SERVER/smart_parking_guard?driver=ODBC+Driver+17+for+SQL+Server&Encrypt=yes&TrustServerCertificate=yes

# Mobile / API login (seeded only when the users table is empty)
ADMIN_EMAIL=admin@smartparking.guard
ADMIN_PASSWORD=admin123
ADMIN_NAME=Security Admin

JWT_SECRET=change-me-to-a-long-random-secret

YOLO_MODEL_PATH=../models/yolo11n.pt
LICENSE_PLATE_MODEL_PATH=../models/license_plate.pt

# Camera — demo = images in the database. For a Redmi phone see "IP Webcam" below.
CAMERA_TYPE=http
CAMERA_URL=http://192.168.0.104:8080/video
CAMERA_USERNAME=rohithm
CAMERA_PASSWORD=Ammumega@1903
```

Use `ODBC+Driver+18+for+SQL+Server` in the URL if Driver 17 is not installed.

Other useful keys (defaults are already in `.env.example`): `API_PREFIX=/api`, `LIVE_MONITORING_ENABLED=true`.

### Redmi phone as camera (IP Webcam)

This is **not** `mobile/.env`. The parking camera is configured only in **`backend/.env`**.

| What | Whose IP | File |
|------|----------|------|
| Phone camera stream | **Redmi** (example `192.168.0.104`) | `backend/.env` → `CAMERA_URL` |
| Mobile app → API | **PC** (example `192.168.0.108`) | `mobile/.env` → `API_BASE_URL` / `WS_URL` |

**Install on the Redmi (once)**

1. Open **Google Play Store**.
2. Install **IP Webcam** (developer: Pavel Khlebovich). Do not use Iriun / DroidCam unless you change the URL format.
3. Grant **Camera** and **Notifications** when asked.
4. Phone and PC must be on the **same Wi-Fi** (not phone mobile data).
5. Open IP Webcam → **Settings**:
   - Turn on **local broadcasting** / LAN only (no cloud required).
   - **Login / password**: set username `rohithm` and password `Ammumega@1903` (must match `backend/.env`).
   - Port can stay **8080** on the phone. That is the phone’s 8080, not the PC’s FastAPI 8080. Change the phone port only if something else on the phone already uses 8080.
6. Tap **Start server**. Leave the app open. The screen shows an IPv4 address such as `http://192.168.0.104:8080`.

**Put this in `backend/.env` (already set on this machine):**

```env
CAMERA_TYPE=http
CAMERA_URL=http://192.168.0.104:8080/video
CAMERA_USERNAME=rohithm
CAMERA_PASSWORD=Ammumega@1903
```

If the IP on the IP Webcam screen is different, change only the host in `CAMERA_URL`. The backend reads `/shot.jpg` from that host (IP Webcam Digest login). After editing `.env`, restart uvicorn.

If login fails with 401, the username/password in the IP Webcam app do not match `.env`. Set them again in the app, or turn login **off** in IP Webcam and leave `CAMERA_USERNAME` / `CAMERA_PASSWORD` empty.

| Setting | File | Name |
|---------|------|------|
| Camera type | `backend/.env` | `CAMERA_TYPE` = `http` |
| Phone stream URL | `backend/.env` | `CAMERA_URL` |
| IP Webcam username | `backend/.env` | `CAMERA_USERNAME` = `rohithm` |
| IP Webcam password | `backend/.env` | `CAMERA_PASSWORD` = `Ammumega@1903` |
| SQL Server password | `backend/.env` | inside `DATABASE_URL` |
| App login (admin) | `backend/.env` | `ADMIN_EMAIL` / `ADMIN_PASSWORD` |
| Phone/emulator → API | `mobile/.env` | `API_BASE_URL` and `WS_URL` (**PC IP**, not Redmi IP) |

To go back to demo mode, set `CAMERA_TYPE=demo` and leave the camera URL empty.

### Detection settings (vehicle + plate)

These live in **`backend/.env`** and can also be changed in the mobile app **Settings** screen (saved at runtime — restart the backend after editing `.env`).

| Setting | Env variable | Recommended | What it does |
|---------|--------------|-------------|--------------|
| Vehicle confidence | `VEHICLE_CONFIDENCE_THRESHOLD` | **0.40** | Accepted vehicle score after YOLO runs (inference uses a lower internal `conf=0.20` for phone/webcam recall). Raise to ~0.50 if you get keyboard false positives. |
| OCR confidence | `OCR_CONFIDENCE_THRESHOLD` | **0.50** | Plate text must be read clearly before accepting. |
| Plate detector | `LICENSE_PLATE_CONFIDENCE_THRESHOLD` | **0.20** | Plate YOLO inside the vehicle box (inference uses internal `conf=0.15`). |
| Scan interval | `LIVE_INTERVAL_SECONDS` | **5** | Seconds between AI scans (gives YOLO+OCR time to finish). |
| Alert cooldown | `DETECTION_COOLDOWN_SECONDS` | **60** | Do not create duplicate alerts for the same plate within 60s. |

```env
VEHICLE_CONFIDENCE_THRESHOLD=0.40
OCR_CONFIDENCE_THRESHOLD=0.50
LICENSE_PLATE_CONFIDENCE_THRESHOLD=0.30
LIVE_INTERVAL_SECONDS=5
```

**IP Webcam tips for better plate reads:**

1. In IP Webcam → **Video preferences** → set resolution **1280×720** or higher.
2. Mount the phone so the **full vehicle and plate** are visible (not keyboard/desk).
3. Use good lighting — avoid pointing at a bright screen.
4. Keep the phone plugged in and IP Webcam **Start server** running.
5. Point the camera at a **real vehicle** with the plate clearly visible — good lighting helps.

**How detection works:**

1. YOLO finds a **vehicle** anywhere in the camera frame (confidence ≥ threshold).
2. Plate YOLO searches **inside the vehicle box only**.
3. EasyOCR reads the plate crop (upscaled for phone cameras).
4. The same plate must appear on **2 consecutive scans** before an alert is created (better accuracy).
5. Plate must match Indian format (e.g. `TN01AB1234`).

### Admin login (mobile app)

This is the **app** login, not the IP Webcam login.

| Field | Value in `backend/.env` (this project) |
|--------|----------------------------------------|
| Email | `rohithm@gmail.com` |
| Password | `Ammumega@1903` |

Do **not** use `admin@smartparking.guard` / `admin123` unless you change `ADMIN_EMAIL` / `ADMIN_PASSWORD` and the `users` table is empty.

**Important:** these values are written into the `users` table **only when the table is empty**. Editing `.env` afterwards changes nothing, because the backend skips seeding as soon as one user exists.

If login fails with *Invalid email or password*, the row in SQL does not match `.env`. Reset it in SSMS, then restart the backend so it seeds again:

```sql
USE smart_parking_guard;
DELETE FROM dbo.users;
```

Nothing references `users` by foreign key, so deleting the row is safe. To check what is actually stored:

```sql
SELECT id, email, name, is_active FROM dbo.users;
```

### Start the API

From `backend/` run  .\.venv\Scripts\Activate.ps1

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

`--host 0.0.0.0` is required so a phone on Wi-Fi can reach your PC.

- Health: http://127.0.0.1:8080/health
- Swagger: http://127.0.0.1:8080/docs

---

## 3. Mobile app

```bash
cd mobile
npm install
copy .env.example .env
```

### File: `mobile/.env`

Only two variables. They must point at **this PC’s IP** and backend port **8080**.

| Device | `API_BASE_URL` | `WS_URL` |
|--------|----------------|----------|
| Android emulator | `http://10.0.2.2:8080/api` | `ws://10.0.2.2:8080/ws/live` |
| iOS simulator | `http://localhost:8080/api` | `ws://localhost:8080/ws/live` |
| Physical phone (same Wi-Fi) | `http://YOUR_PC_LAN_IP:8080/api` | `ws://YOUR_PC_LAN_IP:8080/ws/live` |

Example for a phone (replace the IP with yours):

```env
API_BASE_URL=http://192.168.0.108:8080/api
WS_URL=ws://192.168.0.108:8080/ws/live
```

`192.168.0.108` is this PC. `192.168.0.104` is the Redmi camera — do not use that in `mobile/.env`.

How to get `YOUR_PC_LAN_IP` on Windows:

```powershell
ipconfig
```

Use the **IPv4 Address** of the Wi-Fi adapter (not `127.0.0.1`, not `10.0.2.2` on a real phone).

After changing `mobile/.env`, restart Metro (stop it and run `npm start` again). Rebuild the app if the new URL does not apply.

### Run the app

Terminal A — backend already running on port 8080.

Terminal B — Metro:

```bash
cd mobile
npm start
```

Terminal C — install on emulator/phone:

```bash
cd mobile
npx react-native run-android
```

iOS: `cd mobile/ios && pod install && cd ..` then `npx react-native run-ios`.

Log in with `rohithm@gmail.com` / `Ammumega@1903` (from `ADMIN_EMAIL` / `ADMIN_PASSWORD` in `backend/.env`).

---

## Paths cheat sheet

| What | Path |
|------|------|
| Backend env | `backend/.env` (from `backend/.env.example`) |
| Mobile env | `mobile/.env` (from `mobile/.env.example`) |
| SQL schema | `backend/schema_mssql.sql` |
| Python deps | `backend/requirements.txt` |
| Backend venv | `backend/.venv` |
| App entry | `backend/app/main.py` (`uvicorn app.main:app`) |
| Vehicle model | `models/yolo11n.pt` → `YOLO_MODEL_PATH` |
| Plate model | `models/license_plate.pt` → `LICENSE_PLATE_MODEL_PATH` |
| Mobile package | `mobile/package.json` |

---

## API (after backend is up)

| Area | Path |
|------|------|
| Health | `GET /health` |
| Login | `POST /api/auth/login` |
| Vehicles | `/api/vehicles` |
| Alerts | `/api/alerts` |
| Dashboard | `/api/dashboard/summary` |
| Live | `/api/live/*` |
| WebSocket | `WS /ws/live?token=<jwt>` |
| Evidence | `/api/evidence/media/*` |

More detail: [backend/README.md](backend/README.md) · [mobile/README.md](mobile/README.md)
