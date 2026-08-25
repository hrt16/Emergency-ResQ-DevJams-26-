"""
In-process rolling Memory Store.

Keeps short-term operational state that should be injected into every LLM
prompt: last sensor readings, recent incidents, trend history, previous
warnings, and the last emergency event. This is intentionally in-memory
(fast, no I/O) — long-term persistence lives in the SQLite Incident log.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone

from config.settings import settings
from models.context_models import FusedContext
from models.llm_models import LLMSafetyResponse
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class IncidentMemoryEntry:
    context_id: str
    timestamp: datetime
    risk_level: str
    overall_risk: float
    summary: str
    alert_required: bool


@dataclass
class TrendPoint:
    timestamp: datetime
    overall_risk: float
    environmental_risk: float
    human_risk: float
    motion_risk: float


class MemoryStore:
    """Thread-safe-ish (single-event-loop) rolling memory of recent state."""

    def __init__(self):
        self.last_context: FusedContext | None = None
        self.last_llm_response: LLMSafetyResponse | None = None
        self.last_emergency: IncidentMemoryEntry | None = None

        self._incidents: deque[IncidentMemoryEntry] = deque(maxlen=settings.memory_max_incidents)
        self._trend: deque[TrendPoint] = deque(maxlen=settings.memory_max_trend_points)
        self._warnings: deque[str] = deque(maxlen=20)

    # ------------------------------------------------------------------
    # Updates
    # ------------------------------------------------------------------

    def update_context(self, context: FusedContext) -> None:
        self.last_context = context
        self._trend.append(
            TrendPoint(
                timestamp=context.timestamp,
                overall_risk=context.risk.overall_risk,
                environmental_risk=context.risk.environmental_risk,
                human_risk=context.risk.human_risk,
                motion_risk=context.risk.motion_risk,
            )
        )

    def record_llm_response(self, context: FusedContext, response: LLMSafetyResponse) -> None:
        self.last_llm_response = response

        entry = IncidentMemoryEntry(
            context_id=context.context_id,
            timestamp=context.timestamp,
            risk_level=response.risk_level.value,
            overall_risk=context.risk.overall_risk,
            summary=response.overall_status or context.summary_text(),
            alert_required=response.alert_required,
        )
        self._incidents.append(entry)

        if response.alert_required:
            self.last_emergency = entry
            self._warnings.append(f"[{entry.timestamp.isoformat()}] {entry.summary}")

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    def recent_incidents(self, limit: int | None = None) -> list[IncidentMemoryEntry]:
        items = list(self._incidents)[::-1]
        return items[:limit] if limit else items

    def recent_warnings(self, limit: int = 5) -> list[str]:
        return list(self._warnings)[-limit:]

    def trend_summary(self, window: int = 10) -> dict:
        """Return a simple trend direction summary over the last `window` points."""
        points = list(self._trend)[-window:]
        if len(points) < 2:
            return {"direction": "stable", "sample_size": len(points)}

        delta = points[-1].overall_risk - points[0].overall_risk
        direction = "increasing" if delta > 0.05 else "decreasing" if delta < -0.05 else "stable"
        return {
            "direction": direction,
            "delta": round(delta, 3),
            "sample_size": len(points),
            "latest_overall_risk": points[-1].overall_risk,
        }

    def as_prompt_dict(self) -> dict:
        """Serializable snapshot suitable for embedding into an LLM prompt."""
        return {
            "recent_incidents": [
                {
                    "timestamp": i.timestamp.isoformat(),
                    "risk_level": i.risk_level,
                    "overall_risk": round(i.overall_risk, 3),
                    "summary": i.summary,
                    "alert_required": i.alert_required,
                }
                for i in self.recent_incidents()
            ],
            "recent_warnings": self.recent_warnings(),
            "trend": self.trend_summary(),
            "last_emergency": (
                {
                    "timestamp": self.last_emergency.timestamp.isoformat(),
                    "summary": self.last_emergency.summary,
                }
                if self.last_emergency
                else None
            ),
        }


# Process-wide singleton — the pipeline is single-process/single-loop.
memory_store = MemoryStore()
