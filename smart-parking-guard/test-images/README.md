# Test images

Clear sample images for vehicle and license-plate detection testing.

| File | What it shows | Expected result |
|------|----------------|-----------------|
| `01_motorcycle_rear_tn50ak4747.jpg` | Rear bike, plate **TN 50 / AK 4747** | Vehicle + plate `TN50AK4747` |
| `02_car_rear_ka01ab1234.jpg` | Rear car, plate **KA 01 / AB 1234** | Vehicle + plate `KA01AB1234` |
| `03_plate_closeup_tn50ak4747.jpg` | Plate crop only | OCR `TN50AK4747` |
| `04_motorcycle_side_no_plate.jpg` | Side view, no plate | Vehicle maybe; **no alert** |

## Regenerate images

```powershell
cd D:\Hackton\HacktonCode\smart-parking-guard\backend
.\.venv\Scripts\Activate.ps1
python ..\scripts\generate_test_images.py
```

## How to test

### Option A — Show on laptop screen (IP Webcam)

1. Open `01_motorcycle_rear_tn50ak4747.jpg` **full screen** on your PC (not zoomed/cropped).
2. Point the **Redmi IP Webcam** at the screen, or better: at a **real parked bike** with the same plate.
3. Run live monitoring — expect plate **TN 50 AK 4747**.

> Avoid photographing a photo on a monitor if you want realistic crops; use a real vehicle when possible.

### Option B — OCR API (single image)

```powershell
curl -X POST "http://localhost:8080/api/ai/ocr/read-image" ^
  -H "Authorization: Bearer YOUR_JWT_TOKEN" ^
  -F "file=@..\test-images\03_plate_closeup_tn50ak4747.jpg"
```

### Option C — Demo camera (backend uses images from DB)

```powershell
cd D:\Hackton\HacktonCode\smart-parking-guard\backend
.\.venv\Scripts\Activate.ps1
python ..\scripts\seed_test_images_to_demo.py
```

Then in `backend/.env` set `CAMERA_TYPE=demo` and restart the backend.

### Register authorized vehicle (no alert)

In the mobile app → **Vehicles** → register plate `TN50AK4747` to get **AUTHORIZED** instead of an alert.
