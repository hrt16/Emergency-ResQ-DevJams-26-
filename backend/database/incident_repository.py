"""
Repository layer for persisting and querying Incident records.
Keeps raw SQLAlchemy usage out of the service/business-logic layers.
"""

from __future__ import annotations

from sqlalchemy import desc, select

from database.orm_models import Incident, SensorLog
from database.session import get_session
from models.incident_models import IncidentCreate
from utils.logger import get_logger

logger = get_logger(__name__)


class IncidentRepository:
    """Async CRUD operations for incidents and sensor logs."""

    async def create_incident(self, data: IncidentCreate) -> Incident:
        async with get_session() as session:
            incident = Incident(
                context_id=data.context_id,
                sensor_json=data.sensor_json,
                mobile_json=data.mobile_json,
                llm_response_json=data.llm_response_json,
                retrieved_documents_json=data.retrieved_documents_json,
                actions_taken_json=data.actions_taken_json,
                risk_score=data.risk_score,
                risk_level=data.risk_level,
                alert_required=data.alert_required,
                resolution_status=data.resolution_status,
                timestamp=data.timestamp,
            )
            session.add(incident)
            await session.flush()
            await session.refresh(incident)
            logger.info(
                "Incident #{} logged (risk_level={}, alert_required={})",
                incident.id,
                incident.risk_level,
                incident.alert_required,
            )
            return incident

    async def get_recent_incidents(self, limit: int = 10) -> list[Incident]:
        async with get_session() as session:
            result = await session.execute(
                select(Incident).order_by(desc(Incident.timestamp)).limit(limit)
            )
            return list(result.scalars().all())

    async def get_incident(self, incident_id: int) -> Incident | None:
        async with get_session() as session:
            result = await session.execute(
                select(Incident).where(Incident.id == incident_id)
            )
            return result.scalar_one_or_none()

    async def update_resolution_status(self, incident_id: int, status: str) -> Incident | None:
        async with get_session() as session:
            result = await session.execute(
                select(Incident).where(Incident.id == incident_id)
            )
            incident = result.scalar_one_or_none()
            if incident:
                incident.resolution_status = status
                await session.flush()
                await session.refresh(incident)
            return incident

    async def log_sensor_frame(self, source: str, payload: dict, risk_score: float = 0.0) -> None:
        async with get_session() as session:
            session.add(SensorLog(source=source, payload_json=payload, risk_score=risk_score))
