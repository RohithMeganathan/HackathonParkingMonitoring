# Mobile (React Native CLI)

Target layout for the Smart Parking Guard mobile app.

## Existing app

Runtime source of truth:

`D:\Hackton\App\SmartParkingGuard\SmartParkingGuard`

That app includes Splash, Login, Dashboard, Live Monitoring, Alerts, Vehicles, Settings, parking zones, React Query, Paper UI, and a WebSocket client for `/ws/live`.

## Phase 12 — wire to live backend

Backend (this repo) now exposes the mobile auth/dashboard stubs:

| Endpoint | Purpose |
|----------|---------|
| `POST /api/auth/login` | JWT login (`ADMIN_EMAIL` / `ADMIN_PASSWORD`) |
| `POST /api/auth/logout` | Acknowledge logout |
| `GET /api/auth/me` | Current operator |
| `GET /api/dashboard` | Home summary |
| `GET /api/vehicles/{id}/history` | Stub `[]` until Phase 13 |

### Demo credentials

- Email: `admin@smartparking.guard`
- Password: `admin123`

### Point the app at the API

1. Start backend on port **8011** (or update `.env`):

```powershell
cd D:\Hackton\HacktonCode\smart-parking-guard\backend
.\.venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8011
```

2. App `.env` (Android emulator):

```
API_BASE_URL=http://10.0.2.2:8011/api
WS_URL=ws://10.0.2.2:8011/ws/live
```

iOS simulator: use `localhost` instead of `10.0.2.2`. Physical device: use your LAN IP.

3. Run the app:

```powershell
cd D:\Hackton\App\SmartParkingGuard\SmartParkingGuard
npm start
# other terminal
npx react-native run-android
```

## Sync plan

- **Phase 12:** Auth + dashboard stubs + mobile env/API alignment
- **Phase 13:** Rich dashboard (repeat offenders, evidence URLs, vehicle history)
- **Phase 14:** Live monitoring AI loop + WebSocket overlays on the mobile feed
- **Phase 15:** Alerts list/details, in-app banner, acknowledge/resolve
- **Phase 16:** Vehicle registry CRUD + authorize/deauthorize
- **Phase 17:** Settings wired to live backend config
- **Phases 18–20:** Docker, testing, final demo

## Phase 17 notes

Settings screen loads/saves via:

- `GET /api/settings`
- `PUT /api/settings`

Includes camera type (demo/http/rtsp), stream URL/username, write-only password, AI thresholds, cooldown, live monitoring, parking zones link, and local notification toggles. Camera passwords are never returned by the API.

## Phase 16 notes

Admins can manage the reserved-parking vehicle registry:

- List / search / filter authorized vs unauthorized
- Register, edit, delete vehicles
- `POST /api/vehicles/{id}/authorize` and `/deauthorize`
- `POST /api/vehicle/check` for plate authorization lookup
- Detection history on vehicle details

## Phase 15 notes

Unauthorized alerts show a strong visual treatment and support:

- Live banner on unauthorized WebSocket events (tap → Alert Details)
- Filters: All / Active / Acked / Resolved
- Evidence images via `/api/evidence/media/...`
- Acknowledge + Resolve actions
- Tab badge for active alerts
- `alertId` included on `unauthorized_vehicle` WS payloads

## Phase 14 notes

While a mobile client is connected to `/ws/live`, the backend processes demo/IP camera frames:

Camera → YOLO → reserved zone → plate → EasyOCR → authorization → evidence/alert → WebSocket

Endpoints:

- `GET /api/live/status`
- `POST /api/live/process` (single cycle for demos)

WebSocket vehicle events now include `boundingBox`, `zonePolygon`, and `imageUrl` (`/api/evidence/media/live/latest_frame.jpg`).

## Phase 13 notes

Dashboard now returns:

- Today counts (vehicles / authorized / unauthorized / active alerts)
- `repeatOffenders` (plates with ≥2 alerts today)
- Latest alert + latest detection (with owner + public evidence image URLs)
- `GET /api/repeat-offenders`
- Real `GET /api/vehicles/{id}/history` from detections
- Evidence images at `/api/evidence/media/...`

Do **not** use Expo.
