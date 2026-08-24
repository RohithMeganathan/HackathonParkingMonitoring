# Smart Parking Guard — Hackathon Submission
## Team RDX

---

## One-line pitch

**Turn any old Android phone into an AI parking guard that detects vehicles, reads license plates, and alerts security instantly — no new CCTV needed.**

---

## Team

| | |
|---|---|
| **Team name** | **RDX** |
| **Project** | Smart Parking Guard |
| **Event** | Hackathon 2026 |
| **Category** | AI · Computer Vision · Mobile Security |

---

## The problem (30 seconds)

Parking areas in apartments, offices, and campuses face the same issues:

- Guards can't watch every camera 24/7
- Unauthorized vehicles take reserved spots
- Manual plate checks are slow and error-prone
- New CCTV systems are expensive

**We need affordable, automated, real-time parking security.**

---

## Our solution (30 seconds)

**Smart Parking Guard** connects to any IP camera (even an old phone) and:

1. **Detects** vehicles with YOLO AI
2. **Reads** license plates with plate detection + OCR
3. **Checks** against an authorized vehicle database
4. **Alerts** the security guard on a mobile app — with photo evidence

---

## How it works

```
📱 IP Webcam (Android)  →  🖥️ FastAPI Backend  →  📲 Mobile App
         │                        │                      │
    Live snapshot            YOLO + OCR              Alerts + Live
                             SQL Server              Monitor
                             Evidence saved
```

**Pipeline (every 5 seconds):**
Camera → Vehicle YOLO → Plate YOLO → EasyOCR → Validate Indian plate → 3-frame consensus → Authorize → Alert

---

## Tech stack

| Layer | Technology |
|-------|------------|
| AI | YOLO11, License Plate YOLO, EasyOCR, OpenCV |
| Backend | Python 3.11, FastAPI, WebSocket |
| Database | Microsoft SQL Server |
| Mobile | React Native (Android) |
| Camera | IP Webcam on Android phone |

---

## Key features

| Feature | Benefit |
|---------|---------|
| Reuse IP Webcam | **$0** extra camera cost |
| Live monitoring | Real-time camera + detection overlay |
| Instant alerts | WebSocket push to guard's phone |
| Vehicle registry | Register authorized plates in app |
| Evidence photos | Every detection saved with snapshot |
| Indian plate support | TN, KA, MH formats + OCR repair |
| Smart consensus | No false alerts from blurry reads |

---

## Live demo script (2 min)

| Step | Action | What judges see |
|------|--------|-----------------|
| 1 | Show IP Webcam running on phone | Camera live on parking area |
| 2 | Open mobile app → Live Monitor | Frame updates every 5 sec |
| 3 | Park unauthorized vehicle in view | YOLO detects motorcycle/car |
| 4 | Wait ~15 sec | Plate read: TN 50 AK 4747 |
| 5 | Open Alerts tab | Red UNAUTHORIZED card with photo |
| 6 | Tap Acknowledge → Resolve | Incident closed |
| 7 | Register plate in Vehicles | Add TN50AK4747 as authorized |
| 8 | Vehicle returns | Shows authorized — no alert |

---

## Impact

- **Low cost** — reuse existing phones as cameras
- **Fast response** — alert within ~15 seconds of stable detection
- **Audit trail** — photo evidence per incident
- **Scalable** — same backend can serve multiple guards via mobile app

---

## What we built

- [x] FastAPI backend with full AI pipeline
- [x] React Native mobile app (5 screens + settings)
- [x] SQL Server database with evidence storage
- [x] Live WebSocket updates
- [x] Indian plate validation and OCR repair
- [x] 29 automated tests passing
- [x] Live demo with IP Webcam

---

## Repository

```
smart-parking-guard/
├── backend/     → FastAPI + AI (port 8080)
├── mobile/      → React Native security app
├── models/      → YOLO weights
├── test-images/ → Sample plates for testing
└── docs/        → This submission + PowerPoint
```

**Setup:** See [README.md](../README.md)

---

## Contact

**Team RDX** · Smart Parking Guard · Hackathon 2026

*Thank you for reviewing our project!*
