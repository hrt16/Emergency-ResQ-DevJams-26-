"""
Prompt Builder — constructs a structured, human-readable prompt for the
Gemma LLM. Never sends raw JSON directly; instead assembles clearly
labeled sections: current environment, sensor summary, mobile AI summary,
historical context (memory), retrieved knowledge (RAG), current risk, and
the required output JSON schema.
"""

from __future__ import annotations

from models.context_models import FusedContext
from utils.json_utils import dumps_pretty

REQUIRED_JSON_SCHEMA = """{
  "overall_status": "string - one-sentence plain-language summary",
  "risk_level": "one of: safe | low | moderate | high | critical",
  "confidence": "float between 0 and 1",
  "reasoning": ["list of short strings explaining WHY, referencing specific sensors/detections/knowledge used"],
  "predicted_next_event": "string - a plausible near-future escalation if nothing is done, or 'none' if safe",
  "recommended_actions": ["list of short recommended human actions"],
  "arduino_action": {
    "buzzer": "boolean - true if an audible alarm should sound now",
    "duration": "integer milliseconds, 0 if buzzer is false"
  },
  "alert_required": "boolean - true if this event should be logged as an incident and escalated"
}"""

SYSTEM_INSTRUCTIONS = """You are an Edge AI Safety Reasoning Engine embedded in a physical monitoring \
system. You receive fused sensor and AI-vision data and must reason carefully about \
real-world danger to people and property.

Rules:
- You MUST respond with ONLY valid JSON matching the required schema below. No prose, \
no markdown code fences, no explanation outside the JSON.
- Base your reasoning on the actual data provided — cite which sensors or detections \
triggered your assessment inside the "reasoning" array.
- Use the retrieved knowledge documents to inform your judgment where relevant, and \
mention when you do so.
- Consider the historical context (memory) to detect worsening trends, not just the \
current snapshot in isolation.
- Predict plausible near-future risks, not only the current state.
- Be conservative with false negatives: if there is meaningful uncertainty about a \
potentially dangerous situation, prefer a higher risk_level over a lower one.
- Do not fabricate sensor readings or detections that were not provided."""


class PromptBuilder:
    """Builds the full structured prompt sent to the LLM."""

    def build(
        self,
        context: FusedContext,
        memory_snapshot: dict,
        retrieved_docs: list[dict],
    ) -> str:
        sections = [
            SYSTEM_INSTRUCTIONS,
            self._section("CURRENT ENVIRONMENT", self._environment_block(context)),
            self._section("SENSOR SUMMARY", self._sensor_block(context)),
            self._section("MOBILE AI SUMMARY", self._mobile_block(context)),
            self._section("HISTORICAL CONTEXT (MEMORY)", dumps_pretty(memory_snapshot)),
            self._section("RETRIEVED KNOWLEDGE", self._rag_block(retrieved_docs)),
            self._section("CURRENT RISK ASSESSMENT (COMPUTED)", self._risk_block(context)),
            self._section("REQUIRED JSON OUTPUT SCHEMA", REQUIRED_JSON_SCHEMA),
        ]
        return "\n\n".join(sections)

    @staticmethod
    def _section(title: str, body: str) -> str:
        return f"=== {title} ===\n{body.strip()}"

    @staticmethod
    def _environment_block(context: FusedContext) -> str:
        return (
            f"Timestamp: {context.timestamp.isoformat()}\n"
            f"Context ID: {context.context_id}\n"
            f"Triggered flags: {', '.join(context.triggered_flags) or 'none'}\n"
            f"Summary: {context.summary_text()}\n"
            f"Device connected: {context.device_health.connected}"
        )

    @staticmethod
    def _sensor_block(context: FusedContext) -> str:
        s = context.sensor_reading
        if s is None:
            return "No Arduino sensor data available for this frame."
        return dumps_pretty(s.model_dump(exclude={"raw"}, mode="json"))

    @staticmethod
    def _mobile_block(context: FusedContext) -> str:
        m = context.mobile_payload
        if m is None:
            return "No mobile AI data available for this frame."
        return dumps_pretty(m.model_dump(exclude={"raw", "pose_keypoints"}, mode="json"))

    @staticmethod
    def _rag_block(retrieved_docs: list[dict]) -> str:
        if not retrieved_docs:
            return "No specifically relevant knowledge documents were retrieved for this event."
        lines = []
        for i, doc in enumerate(retrieved_docs, start=1):
            category = doc.get("metadata", {}).get("category", "general")
            lines.append(f"[{i}] ({category}) {doc['text']}")
        return "\n\n".join(lines)

    @staticmethod
    def _risk_block(context: FusedContext) -> str:
        r = context.risk
        return (
            f"environmental_risk: {r.environmental_risk:.2f}\n"
            f"human_risk: {r.human_risk:.2f}\n"
            f"motion_risk: {r.motion_risk:.2f}\n"
            f"overall_risk: {r.overall_risk:.2f}\n"
            f"confidence_score: {r.confidence_score:.2f}"
        )


prompt_builder = PromptBuilder()
