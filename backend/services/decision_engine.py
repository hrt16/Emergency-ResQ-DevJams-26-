"""
Decision Engine — interprets the validated LLM response together with the
computed fusion risk score to decide whether emergency action/alert is required.
"""

from __future__ import annotations

from config.settings import settings
from models.context_models import FusedContext
from models.llm_models import LLMSafetyResponse, RiskLevel
from utils.logger import get_logger

logger = get_logger(__name__)

_CRITICAL_LEVELS = {RiskLevel.HIGH, RiskLevel.CRITICAL}


class DecisionEngine:
    """Combines LLM judgment + numeric risk to evaluate alert status."""

    def should_alert(self, context: FusedContext, llm_response: LLMSafetyResponse) -> bool:
        """
        Alert if the LLM explicitly says so, OR if either the LLM risk level
        or the independently computed fusion risk score crosses the
        configured thresholds. This dual-check guards against LLM
        under-reporting.
        """
        if llm_response.alert_required:
            return True
        if llm_response.risk_level in _CRITICAL_LEVELS:
            return True
        if context.risk.overall_risk >= settings.risk_threshold_alert:
            return True
        return False

    async def evaluate_and_act(
        self, context: FusedContext, llm_response: LLMSafetyResponse
    ) -> dict:
        """
        Main decision entry point. Returns a dict describing the decision outcome,
        to be persisted alongside the incident record.
        """
        alert = self.should_alert(context, llm_response)
        actions_taken: dict = {
            "alert_triggered": alert,
            "risk_level": llm_response.risk_level.value,
        }

        if not alert:
            logger.debug(
                "No alert triggered for context {} (overall_risk={:.2f}, llm_risk={})",
                context.context_id,
                context.risk.overall_risk,
                llm_response.risk_level.value,
            )
            return actions_taken

        logger.warning(
            "ALERT: context={} risk_level={} overall_risk={:.2f} status='{}'",
            context.context_id,
            llm_response.risk_level.value,
            context.risk.overall_risk,
            llm_response.overall_status,
        )

        return actions_taken
