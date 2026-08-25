"""
Pydantic models describing sensor payloads received from the Arduino Uno
over Serial, and command payloads sent back to it.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class ArduinoSensorReading(BaseModel):
    """A single normalized reading frame from the Arduino."""

    temperature_c: float | None = Field(default=None, description="Temperature in Celsius")
    humidity_pct: float | None = Field(default=None, description="Relative humidity %")
    smoke_detected: bool = Field(default=False)
    gas_detected: bool = Field(default=False)
    gas_ppm: float | None = Field(default=None, description="Gas concentration in ppm, if available")
    flame_detected: bool = Field(default=False)
    motion_detected: bool = Field(default=False)
    vibration_detected: bool = Field(default=False)
    distance_cm: float | None = Field(default=None, description="Ultrasonic distance reading")
    light_level: float | None = Field(default=None, description="Ambient light level (raw or lux)")

    device_id: str = Field(default="arduino-uno-01")
    raw: dict | None = Field(default=None, description="Original raw payload for audit/debug")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "temperature_c": 42.5,
                "humidity_pct": 55.0,
                "smoke_detected": True,
                "gas_detected": False,
                "gas_ppm": 120.0,
                "flame_detected": False,
                "motion_detected": True,
                "vibration_detected": False,
                "distance_cm": 34.2,
                "light_level": 310.0,
                "device_id": "arduino-uno-01",
            }
        }
    )


class ArduinoCommand(BaseModel):
    """A command sent from the backend to the Arduino."""

    buzzer: bool = False
    duration: int = Field(default=0, ge=0, description="Buzzer duration in ms")
    led: bool | None = None
    relay: bool | None = None
    motor_speed: int | None = Field(default=None, ge=0, le=255)
    display_message: str | None = Field(default=None, max_length=64)

    def to_wire_json(self) -> dict:
        """Return only the non-None fields for a compact wire payload."""
        return {k: v for k, v in self.model_dump().items() if v is not None}


class DeviceHealth(BaseModel):
    """Health/status information about the Arduino connection."""

    connected: bool = False
    port: str | None = None
    last_seen: datetime | None = None
    reconnect_attempts: int = 0
    error: str | None = None
