"""
Pydantic models describing the structured JSON contract expected from the
Gemma LLM, and its validation result wrapper.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class RiskLevel(str, Enum):
    SAFE = "safe"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class ArduinoActionDirective(BaseModel):
    buzzer: bool = False
    duration: int = Field(default=0, ge=0, le=60000)


class LLMSafetyResponse(BaseModel):
    """The exact structured JSON schema the LLM must return."""

    overall_status: str = Field(default="", description="Short human-readable status summary")
    risk_level: RiskLevel = RiskLevel.SAFE
    confidence: float = Field(default=0.0, ge=0, le=1)
    reasoning: list[str] = Field(default_factory=list)
    predicted_next_event: str = ""
    recommended_actions: list[str] = Field(default_factory=list)
    arduino_action: ArduinoActionDirective = Field(default_factory=ArduinoActionDirective)
    alert_required: bool = False

    @field_validator("confidence", mode="before")
    @classmethod
    def _coerce_confidence(cls, v):
        if v is None:
            return 0.0
        try:
            f = float(v)
        except (TypeError, ValueError):
            return 0.0
        return max(0.0, min(1.0, f))

    @field_validator("risk_level", mode="before")
    @classmethod
    def _coerce_risk_level(cls, v):
        if isinstance(v, str):
            normalized = v.strip().lower()
            valid = {e.value for e in RiskLevel}
            if normalized in valid:
                return normalized
        return RiskLevel.SAFE


class LLMValidationResult(BaseModel):
    """Wraps the outcome of parsing + validating raw LLM text output."""

    success: bool
    response: LLMSafetyResponse | None = None
    raw_text: str = ""
    error: str | None = None
    attempts: int = 1
