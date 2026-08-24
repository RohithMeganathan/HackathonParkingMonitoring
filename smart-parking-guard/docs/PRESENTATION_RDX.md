# Smart Parking Guard — Presentation Guide
## Team RDX · Hackathon 2026

> **Present with:** `docs/Smart_Parking_Guard_Team_RDX.pptx` (PowerPoint)  
> **Or in browser:** open `docs/presentation.html` (arrow keys to navigate)  
> **Submission doc:** `docs/HACKATHON_SUBMISSION.md`

---

## Slide 1 — Title *(30 sec)*

**Say:**  
*"Good evening! We are Team RDX. Our project is Smart Parking Guard — an AI system that turns any old Android phone into a parking security camera. It detects vehicles, reads license plates, and alerts security instantly. No new CCTV needed."*

**On screen:** Title + Team RDX badge

---

## Slide 2 — The Problem *(45 sec)*

**Say:**  
*"Every apartment, office, and campus has the same problem. Guards can't watch cameras 24/7. Unauthorized vehicles park in reserved spots. Manual plate checks are slow. And new CCTV costs lakhs. We needed a cheap, automated solution."*

**Key points:**
- 24/7 monitoring gap
- Unauthorized parking
- Expensive CCTV
- Late alerts

---

## Slide 3 — Our Solution *(45 sec)*

**Say:**  
*"Smart Parking Guard connects to any IP camera — even an old phone running IP Webcam. Our AI detects the vehicle, reads the Indian license plate, checks it against a database, and sends an instant alert to the guard's mobile app with a photo."*

**Key points:**
- Detect → Read → Authorize → Alert
- Zero new hardware

---

## Slide 4 — Impact Stats *(30 sec)*

**Say:**  
*"Three numbers: zero extra camera cost, five-second detection cycle, and 100% evidence saved for every incident."*

| Stat | Meaning |
|------|---------|
| $0 | Reuse Android phone as camera |
| ~5 sec | Scan interval |
| 100% | Photo evidence per alert |

---

## Slide 5 — AI Pipeline *(60 sec)*

**Say:**  
*"Every 5 seconds: the camera sends a snapshot. YOLO finds the vehicle. A second YOLO model finds the plate. EasyOCR reads it. We validate Indian format like TN 50 AK 4747. Three frames must agree before we alert — so blurry reads don't create false alarms."*

**Flow:** Camera → Detect → Plate → Validate → Check → Alert

---

## Slide 6 — Tech Stack *(30 sec)*

**Say:**  
*"YOLO and EasyOCR for AI. FastAPI backend with WebSocket for real-time updates. SQL Server for evidence. React Native mobile app for guards."*

---

## Slide 7 — Mobile App *(45 sec)*

**Say:**  
*"The guard uses our mobile app: Dashboard for overview, Live Monitor for the camera feed, Alerts for incidents, and Vehicles to register authorized plates."*

---

## Slide 8 — Innovation *(45 sec)*

**Say:**  
*"What makes us different: we reuse existing cameras, use dual YOLO models, support Indian plates with OCR repair, multi-pass voting, and smart deduplication so one bike doesn't create four alerts."*

---

## Slide 9 — Live Demo *(2 min)*

**Do this live:**

1. Show IP Webcam running on phone
2. Open mobile → Live Monitor
3. Point camera at vehicle (unauthorized plate)
4. Wait ~15 sec → show alert with photo
5. Acknowledge → Resolve
6. (Optional) Register plate → show authorized on next scan

---

## Slide 10 — Results *(30 sec)*

**Say:**  
*"We have a fully working prototype with 29 automated tests, real IP Webcam detection, and Indian plate support. It's ready for production with multi-camera and cloud deployment."*

---

## Slide 11 — Thank You *(15 sec)*

**Say:**  
*"Thank you! We're Team RDX. Smart Parking Guard — secure parking without expensive CCTV. Happy to demo or answer questions."*

---

## Judge Q&A — Quick answers

| Question | Answer |
|----------|--------|
| What if plate is blurry? | 3-frame consensus + multi-pass OCR rejects single bad reads |
| Indian plates only? | Yes, validated for TN, KA, MH etc. — extensible |
| Camera cost? | Zero — reuse Android phone with IP Webcam |
| How fast is alert? | ~15 sec after stable plate read (3 frames × 5 sec) |
| Database? | SQL Server — vehicles, alerts, evidence photos |
| Open source? | Full project in repo with README setup guide |

---

## Files for judges

| File | Purpose |
|------|---------|
| `Smart_Parking_Guard_Team_RDX.pptx` | Main presentation |
| `presentation.html` | Browser slideshow |
| `HACKATHON_SUBMISSION.md` | One-page submission summary |
| `SUPPORTING_DOCUMENTATION.md` | Full technical report |
| `../README.md` | Setup & run instructions |
