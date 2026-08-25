"""
Event Detector — a lightweight gate that decides whether a fused context
frame is "noteworthy" enough to warrant the expensive RAG + LLM reasoning
cycle. Prevents flooding the local LLM with a full inference call for
every single idle sensor tick.
"""

from __future__ import annotations

from config.settings import settings
from models.context_models import FusedContext


class EventDetector:
    """Decides whether a fused context should trigger full reasoning."""

    def __init__(self, min_risk_threshold: float = 0.15):
        # Any risk above this floor, or any triggered flag, is worth reasoning about.
        self.min_risk_threshold = min_risk_threshold

    def is_noteworthy(self, context: FusedContext) -> bool:
        if context.triggered_flags:
            return True
        if context.risk.overall_risk >= self.min_risk_threshold:
            return True
        if context.risk.overall_risk >= settings.risk_threshold_alert:
            return True
        return False
