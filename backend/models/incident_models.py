"""
Pydantic models used for creating/serializing incident records — the
API-facing counterparts of the SQLAlchemy `Incident` ORM model.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class IncidentCreate(BaseModel):
    context_id: str
    sensor_json: dict | None = None
    mobile_json: dict | None = None
    llm_response_json: dict | None = None
    retrieved_documents_json: list[dict] = Field(default_factory=list)
    actions_taken_json: dict | None = None
    risk_score: float = 0.0
    risk_level: str = "safe"
    alert_required: bool = False
    resolution_status: str = "open"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IncidentRead(IncidentCreate):
    id: int

    class Config:
        from_attributes = True
