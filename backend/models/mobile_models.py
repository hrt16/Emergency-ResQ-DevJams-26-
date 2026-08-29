"""
Pydantic models describing AI inference payloads streamed from the mobile edge
application over WebSocket (human, fire, smoke detections, tracking, metrics, audio, IMU, GPS).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, model_validator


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


class DetectionItem(BaseModel):
    """Normalized single bounding box detection from edge YOLO vision."""

    className: str = Field(alias="class", default="unknown")
    confidence: float = Field(default=0.0, ge=0, le=1)
    bbox: list[float] = Field(default_factory=list, description="[xmin, ymin, xmax, ymax]")
    track_id: int = -1

    model_config = ConfigDict(populate_by_name=True)


class EdgeMetrics(BaseModel):
    """High-level summary metrics computed directly on edge device."""

    human_count: int = 0
    fire_detected: bool = False
    smoke_detected: bool = False


class EvacuationDirectiveResponse(BaseModel):
    """Real-time feedback payload sent from laptop node back to mobile edge app."""

    warning_level: str = "ALL_CLEAR"  # RED_ALERT, YELLOW_ALERT, ALL_CLEAR
    rescue_path: list[str] = Field(default_factory=list)
    actionable_instructions: str = ""
    trapped_occupants_count: int = 0
    destination_exit: str = ""
    timestamp: int = Field(default_factory=lambda: int(datetime.now(timezone.utc).timestamp()))


class MobileAIPayload(BaseModel):

    """
    Unified inference frame supporting both standard and enhanced edge payloads.
    """

    device_id: str = Field(default="hydra_edge_01", alias="node_id")
    node_id: str = Field(default="N-104", description="Current floor plan node ID, e.g. N-104")
    zone_id: str = Field(default="Zone-N-104")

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
    detections: list[DetectionItem] = Field(default_factory=list, description="Structured edge detections")
    metrics: EdgeMetrics | None = None
    audio_transcript: str | None = None
    audio_state: dict | None = Field(default=None, description="Voice transcript & Cash-Rule state")
    frame_base64: str | None = Field(default=None, description="Base64 encoded live camera JPEG frame for backend video feed")
    image_base64: str | None = Field(default=None, description="Alternative alias for live camera frame")

    raw: dict | None = Field(default=None, description="Original raw payload for audit/debug")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="before")
    @classmethod
    def _normalize_incoming_fields(cls, values: Any) -> Any:
        if not isinstance(values, dict):
            return values

        # Handle nested audio_state if present
        if "audio_state" in values and isinstance(values["audio_state"], dict):
            transcript = values["audio_state"].get("transcript")
            if transcript and not values.get("audio_transcript"):
                values["audio_transcript"] = transcript

        # Handle nested 'metrics' if present
        if "metrics" in values and isinstance(values["metrics"], dict):
            m = values["metrics"]
            if "human_count" in m and "person_count" not in values:
                values["person_count"] = m["human_count"]
                values["person_detected"] = m["human_count"] > 0
            if "fire_detected" in m:
                values["fire_detected"] = m["fire_detected"]
            if "smoke_detected" in m:
                values["smoke_detected"] = m["smoke_detected"]

        # If 'detections' list is present, populate bounding_boxes and labels
        if "detections" in values and isinstance(values["detections"], list):
            labels = []
            max_conf = 0.0
            for d in values["detections"]:
                if isinstance(d, dict):
                    c_name = d.get("class", d.get("className", "unknown"))
                    conf = float(d.get("confidence", 0.0))
                else:
                    c_name = getattr(d, "className", getattr(d, "class", "unknown"))
                    conf = float(getattr(d, "confidence", 0.0))
                labels.append(c_name)
                if conf > max_conf:
                    max_conf = conf
                if c_name in ("human", "person", "face", "helmet"):
                    values["person_detected"] = True
                elif c_name == "fire":
                    values["fire_detected"] = True
                elif c_name == "smoke":
                    values["smoke_detected"] = True
                elif c_name in ("goggles", "safety_goggles"):
                    pass
                elif c_name in ("hazmat_suit", "safety_suit"):
                    pass

            if labels and not values.get("camera_labels"):
                values["camera_labels"] = list(set(labels))
            if max_conf > 0 and values.get("detection_confidence") is None:
                values["detection_confidence"] = max_conf

        # Ensure node_id defaults properly
        if "node_id" in values and values["node_id"].startswith("N-"):
            values["node_id"] = values["node_id"]
        elif "zone_id" in values and "N-" in values["zone_id"]:
            parts = values["zone_id"].split("-")
            for p in parts:
                if p.startswith("10") or p.startswith("20"):
                    values["node_id"] = f"N-{p}"

        return values

    model_config = ConfigDict(populate_by_name=True)


# Backwards compatibility alias
EdgeTelemetryPayload = MobileAIPayload

