"""
Fusion Engine — merges the latest Arduino sensor reading and mobile AI
payload into a single standardized `FusedContext`, computing environmental,
human, and motion risk scores plus an overall confidence score.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from models.arduino_models import ArduinoSensorReading, DeviceHealth
from models.context_models import FusedContext, RiskBreakdown
from models.mobile_models import MobileAIPayload
from utils.logger import get_logger
from utils.risk_utils import clamp, combine_risks, normalize

logger = get_logger(__name__)


class FusionEngine:
    """Combines multimodal sensor + AI data into a unified risk context."""

    def build_context(
        self,
        sensor_reading: ArduinoSensorReading | None,
        mobile_payload: MobileAIPayload | None,
        device_health: DeviceHealth | None = None,
    ) -> FusedContext:
        env_risk = self._environmental_risk(sensor_reading, mobile_payload)
        human_risk = self._human_risk(mobile_payload)
        motion_risk = self._motion_risk(sensor_reading, mobile_payload)

        overall_risk = combine_risks(env_risk, human_risk, motion_risk)
        confidence = self._confidence_score(sensor_reading, mobile_payload)

        flags = self._collect_flags(sensor_reading, mobile_payload)

        context = FusedContext(
            context_id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc),
            sensor_reading=sensor_reading,
            mobile_payload=mobile_payload,
            risk=RiskBreakdown(
                environmental_risk=env_risk,
                human_risk=human_risk,
                motion_risk=motion_risk,
                overall_risk=overall_risk,
                confidence_score=confidence,
            ),
            device_health=device_health or DeviceHealth(),
            triggered_flags=flags,
        )

        logger.debug(
            "Fused context {} -> overall_risk={:.2f} (env={:.2f}, human={:.2f}, motion={:.2f}, conf={:.2f})",
            context.context_id,
            overall_risk,
            env_risk,
            human_risk,
            motion_risk,
            confidence,
        )
        return context

    # ------------------------------------------------------------------
    # Risk sub-scores
    # ------------------------------------------------------------------

    def _environmental_risk(
        self,
        s: ArduinoSensorReading | None,
        m: MobileAIPayload | None = None,
    ) -> float:
        components: list[float] = []

        if s is not None:
            if s.smoke_detected:
                components.append(0.9)
            if s.flame_detected:
                components.append(0.95)
            if s.gas_detected:
                gas_severity = normalize(s.gas_ppm, 0, 1000) if s.gas_ppm is not None else 0.7
                components.append(max(0.6, gas_severity))
            if s.temperature_c is not None:
                components.append(normalize(s.temperature_c, 45, 80))
            if s.vibration_detected:
                components.append(0.3)

        if m is not None:
            if m.fire_detected:
                components.append(0.95)
            if m.smoke_detected:
                components.append(0.9)

        if not components:
            return 0.0
        return combine_risks(*components)

    def _human_risk(self, m: MobileAIPayload | None) -> float:
        if m is None:
            return 0.0

        components: list[float] = []

        if m.fall_detected:
            components.append(max(0.75, m.fall_confidence or 0.75))
        if m.person_detected:
            if m.fire_detected or m.smoke_detected:
                # Trapped human in active fire hazard zone
                components.append(0.9)
            elif m.detection_confidence:
                components.append(0.1 * m.detection_confidence)

        if not components:
            return 0.0
        return combine_risks(*components)

    def _motion_risk(
        self,
        s: ArduinoSensorReading | None,
        m: MobileAIPayload | None,
    ) -> float:
        components: list[float] = []

        if s is not None and s.motion_detected and s.vibration_detected:
            components.append(0.4)

        if m is not None and m.motion_speed is not None:
            components.append(normalize(abs(m.motion_speed), 3.0, 12.0))

        if s is not None and s.distance_cm is not None and s.distance_cm < 15:
            components.append(0.5)

        if not components:
            return 0.0
        return combine_risks(*components)

    def _confidence_score(
        self,
        s: ArduinoSensorReading | None,
        m: MobileAIPayload | None,
    ) -> float:
        scores = []
        if s is not None:
            scores.append(0.8)
        if m is not None and m.detection_confidence is not None:
            scores.append(m.detection_confidence)
        if m is not None and m.fall_detected and m.fall_confidence is not None:
            scores.append(m.fall_confidence)

        if not scores:
            return 0.0
        return clamp(sum(scores) / len(scores))

    def _collect_flags(
        self,
        s: ArduinoSensorReading | None,
        m: MobileAIPayload | None,
    ) -> list[str]:
        flags: list[str] = []
        if s:
            if s.smoke_detected:
                flags.append("smoke_detected")
            if s.flame_detected:
                flags.append("flame_detected")
            if s.gas_detected:
                flags.append("gas_detected")
            if s.vibration_detected:
                flags.append("vibration_detected")
            if s.distance_cm is not None and s.distance_cm < 15:
                flags.append("proximity_hazard")
        if m:
            if m.fire_detected:
                flags.append("camera_fire_detected")
            if m.smoke_detected:
                flags.append("camera_smoke_detected")
            if m.person_detected and (m.fire_detected or m.smoke_detected):
                flags.append("trapped_victims_in_hazard_zone")
            if m.fall_detected:
                flags.append("fall_detected")
            if m.motion_speed is not None and abs(m.motion_speed) > 8:
                flags.append("high_speed_motion")
        return flags

