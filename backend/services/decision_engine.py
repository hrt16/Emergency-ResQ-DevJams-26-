"""
Decision Engine — interprets the validated LLM response together with the
computed fusion risk score to decide whether emergency action is required.
Delegates actual actuation to the Action Engine.
"""

from __future__ import annotations

from config.settings import settings
from models.arduino_models import ArduinoCommand
from models.context_models import FusedContext
from models.llm_models import LLMSafetyResponse, RiskLevel
from services.action_engine import ActionEngine
from utils.logger import get_logger

logger = get_logger(__name__)

_CRITICAL_LEVELS = {RiskLevel.HIGH, RiskLevel.CRITICAL}


class DecisionEngine:
    """Combines LLM judgment + numeric risk to trigger safety actions."""

    def __init__(self, action_engine: ActionEngine):
        self.action_engine = action_engine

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
        Main decision entry point. Returns a dict describing what actions
        were taken, to be persisted alongside the incident record.
        """
        alert = self.should_alert(context, llm_response)
        actions_taken: dict = {"alert_triggered": alert, "arduino_command_sent": False}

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

        command = self._build_arduino_command(context, llm_response)
        sent = await self.action_engine.trigger_alert(command)
        actions_taken["arduino_command_sent"] = sent
        actions_taken["arduino_command"] = command.to_wire_json()

        return actions_taken

    def _build_arduino_command(
        self, context: FusedContext, llm_response: LLMSafetyResponse
    ) -> ArduinoCommand:
        directive = llm_response.arduino_action
        buzzer = directive.buzzer or llm_response.risk_level in _CRITICAL_LEVELS
        duration = directive.duration if directive.duration > 0 else settings.default_buzzer_duration_ms

        return ArduinoCommand(buzzer=buzzer, duration=duration if buzzer else 0)
