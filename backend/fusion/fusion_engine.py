"""
Fusion Engine — processes mobile AI telemetry payloads into a standardized
`FusedContext`, computing environmental, human, and motion risk scores plus an overall
confidence score.

Implements a 5-frame Temporal Window Filter (Sliding Queue) to eliminate false positives
from warm indoor lighting and transient object misclassifications:
- Confirms events only if detected in >= 3 of the last 5 consecutive frames.
- Dynamic confidence thresholds:
    * fire >= 0.65
    * smoke >= 0.50
    * human >= 0.45
    * goggles / hazmat_suit >= 0.55
"""

from __future__ import annotations

import uuid
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict

from models.context_models import FusedContext, RiskBreakdown
from models.mobile_models import MobileAIPayload
from utils.logger import get_logger
from utils.risk_utils import clamp, combine_risks, normalize

logger = get_logger(__name__)

# Dynamic class confidence thresholds
FIRE_CONF_THRESHOLD = 0.65
SMOKE_CONF_THRESHOLD = 0.50
HUMAN_CONF_THRESHOLD = 0.45
PPE_CONF_THRESHOLD = 0.55

TEMPORAL_WINDOW_SIZE = 5
CONFIRMATION_MIN_COUNT = 3


@dataclass
class FrameDetectionState:
    fire: bool = False
    smoke: bool = False
    human: bool = False
    goggles: bool = False
    hazmat: bool = False
    fall: bool = False
    human_count: int = 0


class FusionEngine:
    """Combines mobile edge AI vision, motion, and audio data into a unified risk context with temporal filtering."""

    def __init__(self, window_size: int = TEMPORAL_WINDOW_SIZE, min_confirm_count: int = CONFIRMATION_MIN_COUNT):
        self.window_size = window_size
        self.min_confirm_count = min_confirm_count
        self._history_by_node: Dict[str, deque[FrameDetectionState]] = {}

    def _get_node_window(self, node_id: str) -> deque[FrameDetectionState]:
        if node_id not in self._history_by_node:
            self._history_by_node[node_id] = deque(maxlen=self.window_size)
        return self._history_by_node[node_id]

    def reset_window(self, node_id: str | None = None) -> None:
        """Resets sliding temporal window for a node or all nodes."""
        if node_id:
            self._history_by_node.pop(node_id, None)
        else:
            self._history_by_node.clear()

    def _extract_frame_detections(self, m: MobileAIPayload) -> FrameDetectionState:
        """Evaluates raw detections in current frame against dynamic class confidence thresholds."""
        raw_fire = False
        raw_smoke = False
        raw_human = False
        raw_goggles = False
        raw_hazmat = False
        raw_fall = bool(m.fall_detected)

        # 1. Check structured detections list
        if m.detections:
            for d in m.detections:
                cname = (d.className or "").lower()
                conf = float(d.confidence)
                if cname == "fire" and conf >= FIRE_CONF_THRESHOLD:
                    raw_fire = True
                elif cname == "smoke" and conf >= SMOKE_CONF_THRESHOLD:
                    raw_smoke = True
                elif cname in ("human", "person", "victim", "face") and conf >= HUMAN_CONF_THRESHOLD:
                    raw_human = True
                elif cname in ("goggles", "safety_goggles") and conf >= PPE_CONF_THRESHOLD:
                    raw_goggles = True
                elif cname in ("hazmat_suit", "safety_suit", "hazmat") and conf >= PPE_CONF_THRESHOLD:
                    raw_hazmat = True

        # 2. Check bounding boxes dict list
        if m.bounding_boxes:
            for b in m.bounding_boxes:
                cname = str(b.get("class_name", b.get("className", ""))).lower()
                conf = float(b.get("confidence", 0.0))
                if cname == "fire" and conf >= FIRE_CONF_THRESHOLD:
                    raw_fire = True
                elif cname == "smoke" and conf >= SMOKE_CONF_THRESHOLD:
                    raw_smoke = True
                elif cname in ("human", "person") and conf >= HUMAN_CONF_THRESHOLD:
                    raw_human = True
                elif cname in ("goggles", "safety_goggles") and conf >= PPE_CONF_THRESHOLD:
                    raw_goggles = True
                elif cname in ("hazmat_suit", "safety_suit", "hazmat") and conf >= PPE_CONF_THRESHOLD:
                    raw_hazmat = True

        # 3. Check direct payload flags with detection_confidence fallback
        def_conf = m.detection_confidence if m.detection_confidence is not None else 0.95
        if m.fire_detected and def_conf >= FIRE_CONF_THRESHOLD:
            raw_fire = True
        if m.smoke_detected and def_conf >= SMOKE_CONF_THRESHOLD:
            raw_smoke = True
        if m.person_detected and def_conf >= HUMAN_CONF_THRESHOLD:
            raw_human = True
        if m.person_count > 0 and def_conf >= HUMAN_CONF_THRESHOLD:
            raw_human = True

        if m.camera_labels:
            for lbl in m.camera_labels:
                lbl_lower = lbl.lower()
                if lbl_lower == "fire" and def_conf >= FIRE_CONF_THRESHOLD:
                    raw_fire = True
                elif lbl_lower == "smoke" and def_conf >= SMOKE_CONF_THRESHOLD:
                    raw_smoke = True
                elif lbl_lower in ("human", "person") and def_conf >= HUMAN_CONF_THRESHOLD:
                    raw_human = True
                elif lbl_lower in ("goggles", "safety_goggles") and def_conf >= PPE_CONF_THRESHOLD:
                    raw_goggles = True
                elif lbl_lower in ("hazmat_suit", "safety_suit", "hazmat") and def_conf >= PPE_CONF_THRESHOLD:
                    raw_hazmat = True

        return FrameDetectionState(
            fire=raw_fire,
            smoke=raw_smoke,
            human=raw_human,
            goggles=raw_goggles,
            hazmat=raw_hazmat,
            fall=raw_fall,
            human_count=m.person_count,
        )

    def build_context(
        self,
        mobile_payload: MobileAIPayload | None,
        use_temporal_filter: bool = True,
    ) -> FusedContext:
        node_id = mobile_payload.node_id if mobile_payload else "default_node"

        confirmed_fire = False
        confirmed_smoke = False
        confirmed_human = False
        confirmed_goggles = False
        confirmed_hazmat = False
        confirmed_fall = False

        if mobile_payload is not None:
            frame_state = self._extract_frame_detections(mobile_payload)

            if use_temporal_filter:
                window = self._get_node_window(node_id)
                window.append(frame_state)

                # Event is confirmed only if detected in >= min_confirm_count (3 out of 5 frames)
                fire_count = sum(1 for f in window if f.fire)
                smoke_count = sum(1 for f in window if f.smoke)
                human_count = sum(1 for f in window if f.human)
                goggles_count = sum(1 for f in window if f.goggles)
                hazmat_count = sum(1 for f in window if f.hazmat)
                fall_count = sum(1 for f in window if f.fall)

                confirmed_fire = fire_count >= self.min_confirm_count
                confirmed_smoke = smoke_count >= self.min_confirm_count
                confirmed_human = human_count >= self.min_confirm_count
                confirmed_goggles = goggles_count >= self.min_confirm_count
                confirmed_hazmat = hazmat_count >= self.min_confirm_count
                confirmed_fall = fall_count >= 1 or bool(mobile_payload.fall_detected)
            else:
                confirmed_fire = frame_state.fire
                confirmed_smoke = frame_state.smoke
                confirmed_human = frame_state.human
                confirmed_goggles = frame_state.goggles
                confirmed_hazmat = frame_state.hazmat
                confirmed_fall = frame_state.fall

        env_risk = self._environmental_risk(confirmed_fire, confirmed_smoke)
        human_risk = self._human_risk(mobile_payload, confirmed_human, confirmed_fire, confirmed_smoke, confirmed_fall)
        motion_risk = self._motion_risk(mobile_payload)

        overall_risk = combine_risks(env_risk, human_risk, motion_risk)
        confidence = self._confidence_score(mobile_payload)

        flags = self._collect_flags(
            mobile_payload,
            confirmed_fire=confirmed_fire,
            confirmed_smoke=confirmed_smoke,
            confirmed_human=confirmed_human,
            confirmed_goggles=confirmed_goggles,
            confirmed_hazmat=confirmed_hazmat,
            confirmed_fall=confirmed_fall,
        )

        context = FusedContext(
            context_id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc),
            mobile_payload=mobile_payload,
            risk=RiskBreakdown(
                environmental_risk=env_risk,
                human_risk=human_risk,
                motion_risk=motion_risk,
                overall_risk=overall_risk,
                confidence_score=confidence,
            ),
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
        confirmed_fire: bool,
        confirmed_smoke: bool,
    ) -> float:
        components: list[float] = []

        if confirmed_fire:
            components.append(0.95)
        if confirmed_smoke:
            components.append(0.9)

        if not components:
            return 0.0
        return combine_risks(*components)

    def _human_risk(
        self,
        m: MobileAIPayload | None,
        confirmed_human: bool,
        confirmed_fire: bool,
        confirmed_smoke: bool,
        confirmed_fall: bool,
    ) -> float:
        if m is None:
            return 0.0

        components: list[float] = []

        if confirmed_fall:
            components.append(max(0.75, m.fall_confidence or 0.75))
        if confirmed_human:
            if confirmed_fire or confirmed_smoke:
                # Trapped human in active hazard zone
                components.append(0.9)
            elif m.detection_confidence:
                components.append(0.1 * m.detection_confidence)
            else:
                components.append(0.1)

        if not components:
            return 0.0
        return combine_risks(*components)

    def _motion_risk(
        self,
        m: MobileAIPayload | None,
    ) -> float:
        if m is None:
            return 0.0

        components: list[float] = []

        if m.motion_speed is not None:
            components.append(normalize(abs(m.motion_speed), 3.0, 12.0))

        if not components:
            return 0.0
        return combine_risks(*components)

    def _confidence_score(
        self,
        m: MobileAIPayload | None,
    ) -> float:
        if m is None:
            return 0.0

        scores = []
        if m.detection_confidence is not None:
            scores.append(m.detection_confidence)
        if m.fall_detected and m.fall_confidence is not None:
            scores.append(m.fall_confidence)

        if not scores:
            return 0.8
        return clamp(sum(scores) / len(scores))

    def _collect_flags(
        self,
        m: MobileAIPayload | None,
        confirmed_fire: bool = False,
        confirmed_smoke: bool = False,
        confirmed_human: bool = False,
        confirmed_goggles: bool = False,
        confirmed_hazmat: bool = False,
        confirmed_fall: bool = False,
    ) -> list[str]:
        if m is None:
            return []

        flags: list[str] = []
        if confirmed_fire:
            flags.append("camera_fire_detected")
        if confirmed_smoke:
            flags.append("camera_smoke_detected")
        if confirmed_human and (confirmed_fire or confirmed_smoke):
            flags.append("trapped_victims_in_hazard_zone")
        if confirmed_fall:
            flags.append("fall_detected")
        if confirmed_goggles:
            flags.append("ppe_goggles_verified")
        if confirmed_hazmat:
            flags.append("ppe_hazmat_verified")
        if m.motion_speed is not None and abs(m.motion_speed) > 8:
            flags.append("high_speed_motion")
        return flags

