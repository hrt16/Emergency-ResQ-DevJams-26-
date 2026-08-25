"""Unit tests for the Fusion Engine risk scoring logic."""

from __future__ import annotations

from fusion.fusion_engine import FusionEngine
from models.arduino_models import ArduinoSensorReading
from models.mobile_models import MobileAIPayload


def test_no_data_yields_zero_risk():
    engine = FusionEngine()
    context = engine.build_context(sensor_reading=None, mobile_payload=None)
    assert context.risk.overall_risk == 0.0
    assert context.triggered_flags == []


def test_smoke_detected_raises_environmental_risk():
    engine = FusionEngine()
    reading = ArduinoSensorReading(smoke_detected=True)
    context = engine.build_context(sensor_reading=reading, mobile_payload=None)
    assert context.risk.environmental_risk > 0.5
    assert "smoke_detected" in context.triggered_flags


def test_fall_detected_raises_human_risk():
    engine = FusionEngine()
    payload = MobileAIPayload(fall_detected=True, fall_confidence=0.9)
    context = engine.build_context(sensor_reading=None, mobile_payload=payload)
    assert context.risk.human_risk >= 0.75
    assert "fall_detected" in context.triggered_flags


def test_combined_hazards_compound_overall_risk():
    engine = FusionEngine()
    reading = ArduinoSensorReading(smoke_detected=True, flame_detected=True, temperature_c=70)
    payload = MobileAIPayload(fall_detected=True, fall_confidence=0.8)
    context = engine.build_context(sensor_reading=reading, mobile_payload=payload)
    assert context.risk.overall_risk > context.risk.environmental_risk
    assert context.risk.overall_risk > context.risk.human_risk


def test_proximity_hazard_flag():
    engine = FusionEngine()
    reading = ArduinoSensorReading(distance_cm=5.0)
    context = engine.build_context(sensor_reading=reading, mobile_payload=None)
    assert "proximity_hazard" in context.triggered_flags
    assert context.risk.motion_risk > 0
