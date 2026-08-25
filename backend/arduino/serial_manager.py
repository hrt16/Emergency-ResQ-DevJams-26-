"""
Async Serial communication manager for the Arduino Uno.

Responsibilities:
  - Continuously read JSON lines from the serial port and push parsed
    `ArduinoSensorReading` objects onto an asyncio.Queue for downstream
    consumption by the Fusion Engine.
  - Automatically reconnect if the serial connection drops or the port
    is temporarily unavailable.
  - Send `ArduinoCommand` payloads back to the device (e.g. buzzer alerts).

Uses `pyserial-asyncio` for non-blocking serial I/O.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import serial_asyncio

from config.settings import settings
from models.arduino_models import ArduinoCommand, ArduinoSensorReading, DeviceHealth
from realtime.broadcaster import dashboard_broadcaster
from utils.json_utils import dumps, safe_extract_json
from utils.logger import get_logger

logger = get_logger(__name__)


class ArduinoSerialManager:
    """Manages a resilient async connection to the Arduino over Serial."""

    def __init__(self, reading_queue: asyncio.Queue[ArduinoSensorReading]):
        self.reading_queue = reading_queue
        self.port = settings.arduino_serial_port
        self.baud_rate = settings.arduino_baud_rate
        self.reconnect_interval = settings.arduino_reconnect_interval_sec

        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._running = False
        self._task: asyncio.Task | None = None

        self.health = DeviceHealth(connected=False, port=self.port)

    async def start(self) -> None:
        """Start the background connect+read loop."""
        self._running = True
        self._task = asyncio.create_task(self._run_forever(), name="arduino-serial-loop")
        logger.info("Arduino serial manager started (port={}, baud={})", self.port, self.baud_rate)

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
        if self._writer:
            self._writer.close()
        logger.info("Arduino serial manager stopped")

    async def _run_forever(self) -> None:
        while self._running:
            try:
                await self._connect_and_listen()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - top-level resilience loop
                self.health.connected = False
                self.health.error = str(exc)
                self.health.reconnect_attempts += 1
                logger.warning(
                    "Arduino connection lost/failed ({}). Retrying in {}s...",
                    exc,
                    self.reconnect_interval,
                )
                await dashboard_broadcaster.emit(
                    "arduino_status",
                    {
                        "connected": False,
                        "port": self.port,
                        "error": str(exc),
                        "reconnect_attempts": self.health.reconnect_attempts,
                    },
                )
                await asyncio.sleep(self.reconnect_interval)

    async def _connect_and_listen(self) -> None:
        logger.info("Attempting to connect to Arduino on {}...", self.port)
        reader, writer = await serial_asyncio.open_serial_connection(
            url=self.port, baudrate=self.baud_rate
        )
        self._reader = reader
        self._writer = writer
        self.health.connected = True
        self.health.error = None
        self.health.last_seen = datetime.now(timezone.utc)
        logger.success("Connected to Arduino on {}", self.port)
        await dashboard_broadcaster.emit(
            "arduino_status", {"connected": True, "port": self.port, "error": None}
        )

        while self._running:
            line_bytes = await asyncio.wait_for(
                reader.readline(), timeout=settings.arduino_read_timeout_sec + 30
            )
            if not line_bytes:
                # Empty read can indicate a dropped connection.
                raise ConnectionError("Empty read from serial port; assuming disconnect")

            self.health.last_seen = datetime.now(timezone.utc)
            await self._handle_line(line_bytes)

    async def _handle_line(self, line_bytes: bytes) -> None:
        try:
            line = line_bytes.decode("utf-8", errors="ignore").strip()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to decode serial line: {}", exc)
            return

        if not line:
            return

        parsed = safe_extract_json(line)
        if parsed is None:
            logger.debug("Non-JSON line from Arduino ignored: {}", line[:120])
            return

        try:
            reading = ArduinoSensorReading(raw=parsed, **parsed)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Malformed Arduino sensor JSON: {} ({})", parsed, exc)
            return

        await self.reading_queue.put(reading)

        await dashboard_broadcaster.emit(
            "arduino_event",
            {
                "raw": parsed,
                "parsed": reading.model_dump(exclude={"raw"}, mode="json"),
                "timestamp": reading.timestamp.isoformat(),
            },
        )

    async def send_command(self, command: ArduinoCommand) -> bool:
        """Send a command back to the Arduino over serial. Returns success flag."""
        if not self._writer or not self.health.connected:
            logger.error("Cannot send Arduino command: not connected")
            return False
        try:
            payload = dumps(command.to_wire_json()) + "\n"
            self._writer.write(payload.encode("utf-8"))
            await self._writer.drain()
            logger.info("Sent Arduino command: {}", payload.strip())
            return True
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to send Arduino command: {}", exc)
            self.health.connected = False
            return False
