"""Unit tests for LLM JSON extraction and schema validation/coercion."""

from __future__ import annotations

from models.llm_models import LLMSafetyResponse, RiskLevel
from utils.json_utils import safe_extract_json


def test_extract_pure_json():
    text = '{"overall_status": "ok", "risk_level": "low"}'
    result = safe_extract_json(text)
    assert result == {"overall_status": "ok", "risk_level": "low"}


def test_extract_json_from_code_fence():
    text = '```json\n{"overall_status": "ok", "risk_level": "high"}\n```'
    result = safe_extract_json(text)
    assert result is not None
    assert result["risk_level"] == "high"


def test_extract_json_embedded_in_prose():
    text = 'Sure, here is the result: {"overall_status": "ok", "risk_level": "critical"} Thanks!'
    result = safe_extract_json(text)
    assert result is not None
    assert result["risk_level"] == "critical"


def test_extract_returns_none_for_garbage():
    assert safe_extract_json("not json at all") is None


def test_llm_response_coerces_bad_risk_level():
    response = LLMSafetyResponse(risk_level="super-duper-dangerous")
    assert response.risk_level == RiskLevel.SAFE


def test_llm_response_clamps_confidence():
    response = LLMSafetyResponse(confidence=1.5)
    assert response.confidence == 1.0
    response2 = LLMSafetyResponse(confidence=-0.3)
    assert response2.confidence == 0.0


def test_llm_response_defaults():
    response = LLMSafetyResponse()
    assert response.risk_level == RiskLevel.SAFE
    assert response.alert_required is False
    assert response.confidence == 0.0
    assert response.reasoning == []
    assert response.recommended_actions == []

