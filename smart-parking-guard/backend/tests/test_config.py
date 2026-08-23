"""Phase 1 configuration tests."""

from app.core.config import Settings, get_settings


def test_settings_load_defaults(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("JWT_SECRET", "unit-test-secret")
    get_settings.cache_clear()

    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        JWT_SECRET="unit-test-secret",
        DATABASE_URL=(
            "mssql+pyodbc://sa:test@localhost/smart_parking_guard"
            "?driver=ODBC+Driver+17+for+SQL+Server&Encrypt=yes&TrustServerCertificate=yes"
        ),
    )

    assert settings.app_name == "Smart Parking Guard"
    assert settings.is_mssql is True
    assert settings.jwt_secret == "unit-test-secret"
    assert settings.camera_type == "demo"

    get_settings.cache_clear()


def test_get_settings_cached() -> None:
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second
    get_settings.cache_clear()
