"""Unit tests for Decision Engine alert threshold logic."""

from __future__ import annotations

import pytest

from models.context_models import FusedContext, RiskBreakdown
from models.llm_models import LLMSafetyResponse, RiskLevel
from services.decision_engine import DecisionEngine


def _make_context(overall_risk: float) -> FusedContext:
    return FusedContext(
        context_id="test-ctx",
        risk=RiskBreakdown(overall_risk=overall_risk),
    )


def test_should_alert_when_llm_flags_alert_required():
    engine = DecisionEngine()
    context = _make_context(overall_risk=0.1)
    response = LLMSafetyResponse(alert_required=True)
    assert engine.should_alert(context, response) is True


def test_should_alert_when_llm_risk_level_high():
    engine = DecisionEngine()
    context = _make_context(overall_risk=0.1)
    response = LLMSafetyResponse(risk_level=RiskLevel.HIGH, alert_required=False)
    assert engine.should_alert(context, response) is True


def test_should_alert_when_computed_risk_exceeds_threshold():
    engine = DecisionEngine()
    context = _make_context(overall_risk=0.99)
    response = LLMSafetyResponse(risk_level=RiskLevel.SAFE, alert_required=False)
    assert engine.should_alert(context, response) is True


def test_should_not_alert_when_all_signals_low():
    engine = DecisionEngine()
    context = _make_context(overall_risk=0.05)
    response = LLMSafetyResponse(risk_level=RiskLevel.SAFE, alert_required=False)
    assert engine.should_alert(context, response) is False


@pytest.mark.asyncio
async def test_evaluate_and_act_returns_alert_decision():
    engine = DecisionEngine()
    context = _make_context(overall_risk=0.95)
    response = LLMSafetyResponse(
        risk_level=RiskLevel.CRITICAL,
        alert_required=True,
        overall_status="Critical hazard detected",
    )

    result = await engine.evaluate_and_act(context, response)

    assert result["alert_triggered"] is True
    assert result["risk_level"] == "critical"

