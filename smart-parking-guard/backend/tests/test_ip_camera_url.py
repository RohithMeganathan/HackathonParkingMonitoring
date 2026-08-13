"""Unit tests for IP camera URL helpers."""

from app.camera.ip_camera import build_stream_url, redact_url


def test_build_stream_url_injects_credentials() -> None:
    url = build_stream_url(
        "rtsp://192.168.1.100:554/stream",
        username="admin",
        password="secret",
    )
    assert url.startswith("rtsp://admin:secret@192.168.1.100:554/")


def test_build_stream_url_keeps_existing_credentials() -> None:
    original = "rtsp://user:pass@192.168.1.100:554/stream"
    assert build_stream_url(original, username="admin", password="secret") == original


def test_redact_url_hides_password() -> None:
    redacted = redact_url("rtsp://admin:secret@192.168.1.100:554/stream")
    assert "secret" not in redacted
    assert "***:***@" in redacted
    assert "192.168.1.100:554" in redacted
