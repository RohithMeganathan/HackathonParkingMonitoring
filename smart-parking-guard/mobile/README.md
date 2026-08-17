# Smart Parking Guard — Mobile App

AI-powered parking security **security monitoring & administration app**, built with
React Native CLI + TypeScript. Turns an organization's existing Wi‑Fi/IP surveillance
camera into a live detection → verification → evidence → alert pipeline for security
personnel.

This is a fresh scaffold (no existing RN CLI project was present to extend), built to
the spec: clean architecture, reusable components, real API/WebSocket integration
points, no fake data in the shipped code paths.

## 1. Setup

```bash
npm install
cp .env.example .env
# edit .env with your backend's real API_BASE_URL and WS_URL

# iOS only
cd ios && pod install && cd ..

npx react-native run-android
# or
npx react-native run-ios
```

Requires a React Native 0.74 toolchain (Node 18+, JDK 17, Android SDK 34 / Xcode 15).

> **Note on this delivery:** this scaffold was generated in a sandboxed environment
> with no network access and no Android/iOS toolchain, so `npm install`,
> `tsc --noEmit`, and the Android/iOS build could not be run here. Run those three
> steps first thing after unzipping — they're the fastest way to catch anything that
> needs adjusting for your exact RN/toolchain versions.

## 2. Architecture

```
src/
  api/            Axios service modules — one file per resource, matching the
                   REST endpoints in the spec (dashboard, vehicles, alerts,
                   camera, parking zones, auth)
  components/     Reusable presentational components (StatCard, AlertCard,
                   DetectionCard, CameraStatus, VehicleCard, badges, states)
  screens/        One folder per screen, matching the 11-screen spec
  navigation/     Auth stack, bottom tabs (Home/Monitor/Alerts/Vehicles),
                   root stack (modal-style screens: Settings, Zone Config,
                   Alert Details, Vehicle Details/Registration)
  services/       websocketService (reconnecting WS client + pub/sub),
                   notificationService (in-app alert banner + sound hook),
                   authStorage (token persistence)
  hooks/          React Query hooks wiring screens to the API + WS layer
  context/        AuthContext — JWT session state, bootstraps from storage
  types/          Shared TypeScript interfaces per domain
  theme/          Color system, typography, spacing — dark security-console palette
  utils/          Date formatting, form validation
  config/         Environment config (no hardcoded URLs/credentials)
```

## 3. Backend integration points

Everything is wired against a clean abstraction, clearly marked, so you can point it
at your real backend without touching UI code:

- **REST base URL**: `src/config/env.ts` reads `API_BASE_URL` from `.env`.
- **WebSocket URL**: same file, `WS_URL`. Connects to `/ws/live` per spec, appended
  with `?token=<jwt>`.
- **Auth**: `src/api/authApi.ts` posts to `/auth/login`; JWT is stored via
  `src/services/authStorage.ts` (AsyncStorage in this scaffold — swap for
  `react-native-keychain` before shipping to production).
- **WS event contract**: `src/types/websocket.ts` matches the spec's payload shape
  (`vehicle_detected`, `authorized_vehicle`, `unauthorized_vehicle`, `camera_status`,
  `system_status`).
- **Push notifications**: `src/services/notificationService.ts` has a marked
  integration point for FCM/Notifee if you want alerts to reach the app in the
  background — the in-app banner + sound path works foregrounded, which is enough
  for a live hackathon demo.
- **Bounding boxes for the AI overlay**: `src/screens/LiveMonitoringScreen/DetectionOverlay.tsx`
  expects normalized (0–1) `boundingBox.vehicle` / `boundingBox.plate` rects from the
  backend per detection event. Until the backend sends real coordinates, only the
  illustrative zone boundary renders — vehicle/plate boxes simply won't draw (no fake
  boxes are shown).

## 4. What's intentionally NOT built

Per the spec's implementation rules, no screens beyond the 11 listed, no fake
random data baked into the shipped code, and no insecure/mock auth flow — every
screen has loading, empty, and error states, and the WebSocket client reconnects
with backoff rather than requiring a manual refresh.

## 5. Demo flow

The Dashboard → Live Monitoring → Alerts → Alert Details → Acknowledge/Resolve path
in `19. HACKATHON DEMO FLOW` of the spec is fully wired end-to-end: an
`unauthorized_vehicle` WS event updates the dashboard stats, prepends the alert list,
and flips the Live Monitoring detail panel — no manual refresh anywhere in that path.
