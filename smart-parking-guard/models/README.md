# Models

Do **not** commit large model binary files to Git.

## Required models

| Model | Env variable | Purpose | Phase |
|-------|--------------|---------|-------|
| `yolo11n.pt` | `YOLO_MODEL_PATH` | Vehicle detection (Ultralytics) | 4 |
| `license_plate.pt` | `LICENSE_PLATE_MODEL_PATH` | License plate detection | 5 |

## Placement

```
smart-parking-guard/
└── models/
    ├── yolo11n.pt
    └── license_plate.pt
```

## Vehicle YOLO (Phase 4)

1. Install backend deps (see `backend/README.md`).
2. On first `VehicleDetector.load()`, the app downloads `yolo11n.pt` when missing and copies it into `models/`.
3. Manual download:

```powershell
cd backend
.\.venv\Scripts\activate
yolo predict model=yolo11n.pt source=..\demo\images
copy yolo11n.pt ..\models\yolo11n.pt
```

```env
YOLO_MODEL_PATH=../models/yolo11n.pt
VEHICLE_CONFIDENCE_THRESHOLD=0.45
```

Vehicle classes: `car`, `motorcycle`, `bus`, `truck`.

## License plate YOLO (Phase 5)

**Required.** The general vehicle model cannot detect plates. Place a dedicated plate YOLO weights file at:

`models/license_plate.pt`

Example community weights (YOLOv8 plate detector):

```powershell
cd D:\Hackton\HacktonCode\smart-parking-guard\models
curl -L -o license_plate.pt "https://github.com/Muhammad-Zeerak-Khan/Automatic-License-Plate-Recognition-using-YOLOv8/raw/main/license_plate_detector.pt"
```

```env
LICENSE_PLATE_MODEL_PATH=../models/license_plate.pt
LICENSE_PLATE_CONFIDENCE_THRESHOLD=0.25
```

If the file is missing, the API returns HTTP 503 with placement instructions. **Fake plate detections are never generated.**

## EasyOCR (Phase 6)

EasyOCR downloads English language models automatically on first `OCRService.load()` / first `/api/ai/ocr/read`.

```env
OCR_CONFIDENCE_THRESHOLD=0.40
```

Never invents plate text — empty/low-confidence results are returned as-is after real inference.
