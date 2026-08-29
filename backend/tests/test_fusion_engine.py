"""Unit tests for the Fusion Engine risk scoring and 5-frame Temporal Window Filter."""

from __future__ import annotations

from fusion.fusion_engine import FusionEngine
from models.mobile_models import DetectionItem, MobileAIPayload


def test_no_data_yields_zero_risk():
    engine = FusionEngine()
    context = engine.build_context(mobile_payload=None)
    assert context.risk.overall_risk == 0.0
    assert context.triggered_flags == []


def test_smoke_detected_raises_environmental_risk():
    engine = FusionEngine()
    payload = MobileAIPayload(smoke_detected=True, detection_confidence=0.85)
    # Feed 3 consecutive frames to satisfy the 3-out-of-5 temporal filter
    for _ in range(3):
        context = engine.build_context(mobile_payload=payload)
    assert context.risk.environmental_risk > 0.5
    assert "camera_smoke_detected" in context.triggered_flags


def test_fall_detected_raises_human_risk():
    engine = FusionEngine()
    payload = MobileAIPayload(fall_detected=True, fall_confidence=0.9)
    context = engine.build_context(mobile_payload=payload)
    assert context.risk.human_risk >= 0.75
    assert "fall_detected" in context.triggered_flags


def test_combined_hazards_compound_overall_risk():
    engine = FusionEngine()
    payload = MobileAIPayload(
        smoke_detected=True,
        fire_detected=True,
        person_detected=True,
        fall_detected=True,
        fall_confidence=0.8,
        detection_confidence=0.9,
    )
    # 3 frames to confirm temporal window
    for _ in range(3):
        context = engine.build_context(mobile_payload=payload)
    assert context.risk.overall_risk > 0.9
    assert "trapped_victims_in_hazard_zone" in context.triggered_flags


def test_motion_speed_hazard_flag():
    engine = FusionEngine()
    payload = MobileAIPayload(motion_speed=9.5)
    context = engine.build_context(mobile_payload=payload)
    assert "high_speed_motion" in context.triggered_flags
    assert context.risk.motion_risk > 0


def test_temporal_window_suppresses_transient_false_positive():
    """Verify that a 1-frame or 2-frame spike does NOT trigger confirmed hazard."""
    engine = FusionEngine()
    # Frame 1: Transient warm lighting false positive (fire=True)
    f1 = MobileAIPayload(node_id="N-104", fire_detected=True, detection_confidence=0.85)
    ctx1 = engine.build_context(f1)
    assert "camera_fire_detected" not in ctx1.triggered_flags
    assert ctx1.risk.environmental_risk == 0.0

    # Frame 2: Second transient frame
    f2 = MobileAIPayload(node_id="N-104", fire_detected=True, detection_confidence=0.85)
    ctx2 = engine.build_context(f2)
    assert "camera_fire_detected" not in ctx2.triggered_flags
    assert ctx2.risk.environmental_risk == 0.0

    # Frame 3: Normal frame
    f3 = MobileAIPayload(node_id="N-104", fire_detected=False)
    ctx3 = engine.build_context(f3)
    assert "camera_fire_detected" not in ctx3.triggered_flags


def test_temporal_window_confirms_after_3_frames():
    """Verify that 3 out of 5 frames confirm the hazard."""
    engine = FusionEngine()
    fire_payload = MobileAIPayload(node_id="N-104", fire_detected=True, detection_confidence=0.9)

    engine.build_context(fire_payload)
    engine.build_context(fire_payload)
    ctx3 = engine.build_context(fire_payload)

    assert "camera_fire_detected" in ctx3.triggered_flags
    assert ctx3.risk.environmental_risk >= 0.95


def test_dynamic_confidence_threshold_suppression():
    """Verify that fire detection below confidence threshold 0.65 is suppressed."""
    engine = FusionEngine()
    # Low-confidence fire (0.55 < 0.65 threshold)
    low_conf_payload = MobileAIPayload(
        node_id="N-104",
        detections=[DetectionItem(className="fire", confidence=0.55)],
    )
    for _ in range(5):
        ctx = engine.build_context(low_conf_payload)
    assert "camera_fire_detected" not in ctx.triggered_flags


def test_ppe_detection_verification():
    """Verify that goggles and hazmat PPE detections are recognized and confirmed."""
    engine = FusionEngine()
    ppe_payload = MobileAIPayload(
        node_id="N-104",
        detections=[
            DetectionItem(className="goggles", confidence=0.75),
            DetectionItem(className="hazmat_suit", confidence=0.80),
        ],
    )
    for _ in range(3):
        ctx = engine.build_context(ppe_payload)
    assert "ppe_goggles_verified" in ctx.triggered_flags
    assert "ppe_hazmat_verified" in ctx.triggered_flags


