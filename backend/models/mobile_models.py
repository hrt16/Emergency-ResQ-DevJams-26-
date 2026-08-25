"""
Pydantic models describing AI inference payloads streamed from the mobile
application over WebSocket (person/fall detection, pose keypoints, depth,
motion, GPS, IMU, camera AI outputs, etc.).
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class Keypoint(BaseModel):
    name: str
    x: float
    y: float
    confidence: float = Field(ge=0, le=1)


class GPSCoordinate(BaseModel):
    latitude: float
    longitude: float
    accuracy_m: float | None = None


class DeviceOrientation(BaseModel):
    pitch: float | None = None
    roll: float | None = None
    yaw: float | None = None


class AccelerometerReading(BaseModel):
    x: float
    y: float
    z: float


class GyroscopeReading(BaseModel):
    x: float
    y: float
    z: float


class MobileAIPayload(BaseModel):
    """A single normalized inference frame from the mobile app."""

    device_id: str = Field(default="mobile-01")
    node_id: str = Field(default="N-101", description="Current floor plan node ID, e.g. N-104")

    person_detected: bool = False
    person_count: int = 0
    fire_detected: bool = False
    smoke_detected: bool = False
    fall_detected: bool = False
    fall_confidence: float | None = Field(default=None, ge=0, le=1)

    pose_keypoints: list[Keypoint] = Field(default_factory=list)
    depth_estimate_m: float | None = None

    motion_x: float | None = None
    motion_y: float | None = None
    motion_speed: float | None = None

    gps: GPSCoordinate | None = None
    orientation: DeviceOrientation | None = None
    accelerometer: AccelerometerReading | None = None
    gyroscope: GyroscopeReading | None = None

    camera_labels: list[str] = Field(default_factory=list, description="Generic camera AI detection labels")
    detection_confidence: float | None = Field(default=None, ge=0, le=1)
    bounding_boxes: list[dict] = Field(default_factory=list, description="YOLO bounding box details")
    audio_state: dict | None = Field(default=None, description="Voice transcript & Cash-Rule state")


    raw: dict | None = Field(default=None, description="Original raw payload for audit/debug")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "device_id": "mobile-01",
                "person_detected": True,
                "person_count": 1,
                "fall_detected": True,
                "fall_confidence": 0.91,
                "motion_speed": 2.3,
                "camera_labels": ["person", "floor"],
                "detection_confidence": 0.88,
            }
        }
    )
