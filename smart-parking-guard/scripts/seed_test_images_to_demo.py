"""Load test-images/*.jpg into media_files as demo camera sources."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = ROOT / "test-images"
BACKEND = ROOT / "backend"

sys.path.insert(0, str(BACKEND))

from app.database.session import SessionLocal  # noqa: E402
from app.services.media_service import MediaService  # noqa: E402


def main() -> None:
    if not TEST_DIR.exists():
        print(f"Missing {TEST_DIR} — run scripts/generate_test_images.py first")
        raise SystemExit(1)

    images = sorted(TEST_DIR.glob("*.jpg"))
    if not images:
        print("No JPG files in test-images/")
        raise SystemExit(1)

    db = SessionLocal()
    try:
        media = MediaService(db)
        for path in images:
            data = path.read_bytes()
            row = media.save_image(
                data,
                category="demo",
                file_name=path.name,
            )
            print(f"Seeded demo image id={row.id} file={path.name}")
        db.commit()
    finally:
        db.close()

    print("\nSet in backend/.env: CAMERA_TYPE=demo")
    print("Restart backend, then open Live Monitoring.")


if __name__ == "__main__":
    main()
