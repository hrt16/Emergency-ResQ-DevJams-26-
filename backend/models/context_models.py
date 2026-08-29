"""
Pydantic models describing the fused, standardized context object produced
by the Fusion Engine, which becomes the primary input to the RAG retriever,
prompt builder, and downstream reasoning pipeline.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from models.mobile_models import MobileAIPayload


class RiskBreakdown(BaseModel):
    environmental_risk: float = Field(default=0.0, ge=0, le=1)
    human_risk: float = Field(default=0.0, ge=0, le=1)
    motion_risk: float = Field(default=0.0, ge=0, le=1)
    overall_risk: float = Field(default=0.0, ge=0, le=1)
    confidence_score: float = Field(default=0.0, ge=0, le=1)


class FusedContext(BaseModel):
    """The unified snapshot of environment + human state at a point in time."""

    context_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    mobile_payload: MobileAIPayload | None = None

    risk: RiskBreakdown = Field(default_factory=RiskBreakdown)

    triggered_flags: list[str] = Field(
        default_factory=list,
        description="Human-readable flags describing what triggered elevated risk, e.g. 'fire_detected', 'fall_detected'",
    )
    routing_plan: dict | None = Field(default=None, description="Dynamic Dijkstra evacuation plan")

    def summary_text(self) -> str:
        """A compact natural-language summary used for RAG queries and prompts."""
        parts = []
        if self.mobile_payload:
            m = self.mobile_payload
            if m.fire_detected:
                parts.append(f"active fire detected at {m.node_id}")
            if m.smoke_detected:
                parts.append(f"smoke detected at {m.node_id}")
            if m.person_detected:
                parts.append(f"{m.person_count} victim(s) identified at {m.node_id}")
            if m.fall_detected:
                parts.append(f"fall detected (confidence {m.fall_confidence})")
            if m.camera_labels:
                parts.append("camera labels: " + ", ".join(m.camera_labels))
            if getattr(m, "audio_transcript", None):
                parts.append(f"audio transcript: '{m.audio_transcript}'")
        return "; ".join(parts) if parts else "no significant events"
