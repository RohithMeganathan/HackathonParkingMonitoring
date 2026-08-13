"""Background live-monitoring loop (camera → AI → WebSocket)."""

from __future__ import annotations

import asyncio
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.runtime_settings import get_runtime_settings
from app.database.session import SessionLocal
from app.services.live_monitoring_service import LiveMonitoringService
from app.websocket.hub import live_hub

logger = get_logger(__name__)


class LiveMonitorWorker:
    """
    Periodically process the latest camera frame while clients are connected
    (or when LIVE_MONITORING_ALWAYS=true).
    """

    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._running = False
        self._last_result: dict[str, Any] | None = None
        self._last_error: str | None = None
        self._cycles = 0

    @property
    def running(self) -> bool:
        return self._running and self._task is not None and not self._task.done()

    def status(self) -> dict[str, Any]:
        env = get_settings()
        runtime = get_runtime_settings().get()
        return {
            "running": self.running,
            "enabled": runtime.live_monitoring_enabled,
            "always": env.live_monitoring_always,
            "interval_seconds": runtime.live_interval_seconds,
            "clients": live_hub.client_count,
            "cycles": self._cycles,
            "last_result": self._last_result,
            "last_error": self._last_error,
        }

    def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._running = True
        self._task = asyncio.create_task(self._loop(), name="live-monitor-worker")
        runtime = get_runtime_settings().get()
        logger.info(
            "Live monitor worker started interval=%ss always=%s",
            runtime.live_interval_seconds,
            get_settings().live_monitoring_always,
        )

    async def stop(self) -> None:
        self._running = False
        task = self._task
        self._task = None
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        logger.info("Live monitor worker stopped")

    async def _loop(self) -> None:
        while self._running:
            env = get_settings()
            runtime = get_runtime_settings().get()
            if not runtime.live_monitoring_enabled:
                await asyncio.sleep(1.0)
                continue

            should_run = env.live_monitoring_always or live_hub.client_count > 0
            if not should_run:
                await asyncio.sleep(1.0)
                continue

            try:
                result = await asyncio.to_thread(self._process_sync)
                self._last_result = {
                    "ok": result.ok,
                    "message": result.message,
                    "plateNumber": result.plate_number,
                    "authorized": result.authorized,
                    "alertCreated": result.alert_created,
                    "vehiclesFound": result.vehicles_found,
                    "imageUrl": result.image_url,
                }
                self._last_error = None
                self._cycles += 1
            except Exception as exc:  # noqa: BLE001
                self._last_error = str(exc)
                logger.exception("Live monitor cycle failed")

            await asyncio.sleep(max(1.0, float(runtime.live_interval_seconds)))

    def _process_sync(self):
        db = SessionLocal()
        try:
            return LiveMonitoringService(db).process_latest_frame()
        finally:
            db.close()


live_monitor_worker = LiveMonitorWorker()
