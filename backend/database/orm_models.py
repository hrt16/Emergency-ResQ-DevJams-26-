"""
SQLAlchemy ORM models for persistent storage of incidents and raw sensor
logs. Uses SQLAlchemy 2.0 declarative style with async engine support.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, Integer, String, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Incident(Base):
    """A fully logged safety incident, including all inputs and outputs."""

    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    context_id: Mapped[str] = mapped_column(String(64), index=True)

    sensor_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    mobile_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    llm_response_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    retrieved_documents_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    actions_taken_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_level: Mapped[str] = mapped_column(String(16), default="safe")
    alert_required: Mapped[bool] = mapped_column(Boolean, default=False)
    resolution_status: Mapped[str] = mapped_column(String(16), default="open")

    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)


class SensorLog(Base):
    """Lightweight rolling log of raw sensor frames (for trend analysis)."""

    __tablename__ = "sensor_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(16))  # "arduino" | "mobile"
    payload_json: Mapped[dict] = mapped_column(JSON)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)
