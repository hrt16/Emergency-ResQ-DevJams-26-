"""Unit tests for Decision Engine alert threshold logic."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from models.context_models import FusedContext, RiskBreakdown
from models.llm_models import ArduinoActionDirective, LLMSafetyResponse, RiskLevel
from services.decision_engine import DecisionEngine


def _make_context(overall_risk: float) -> FusedContext:
    return FusedContext(
        context_id="test-ctx",
        risk=RiskBreakdown(overall_risk=overall_risk),
    )


def test_should_alert_when_llm_flags_alert_required():
    engine = DecisionEngine(action_engine=AsyncMock())
    context = _make_context(overall_risk=0.1)
    response = LLMSafetyResponse(alert_required=True)
    assert engine.should_alert(context, response) is True


def test_should_alert_when_llm_risk_level_high():
    engine = DecisionEngine(action_engine=AsyncMock())
    context = _make_context(overall_risk=0.1)
    response = LLMSafetyResponse(risk_level=RiskLevel.HIGH, alert_required=False)
    assert engine.should_alert(context, response) is True


def test_should_alert_when_computed_risk_exceeds_threshold():
    engine = DecisionEngine(action_engine=AsyncMock())
    context = _make_context(overall_risk=0.99)
    response = LLMSafetyResponse(risk_level=RiskLevel.SAFE, alert_required=False)
    assert engine.should_alert(context, response) is True


def test_should_not_alert_when_all_signals_low():
    engine = DecisionEngine(action_engine=AsyncMock())
    context = _make_context(overall_risk=0.05)
    response = LLMSafetyResponse(risk_level=RiskLevel.SAFE, alert_required=False)
    assert engine.should_alert(context, response) is False


@pytest.mark.asyncio
async def test_evaluate_and_act_triggers_action_engine():
    mock_action_engine = AsyncMock()
    mock_action_engine.trigger_alert.return_value = True

    engine = DecisionEngine(action_engine=mock_action_engine)
    context = _make_context(overall_risk=0.95)
    response = LLMSafetyResponse(
        risk_level=RiskLevel.CRITICAL,
        alert_required=True,
        arduino_action=ArduinoActionDirective(buzzer=True, duration=3000),
    )

    result = await engine.evaluate_and_act(context, response)

    assert result["alert_triggered"] is True
    assert result["arduino_command_sent"] is True
    mock_action_engine.trigger_alert.assert_awaited_once()
