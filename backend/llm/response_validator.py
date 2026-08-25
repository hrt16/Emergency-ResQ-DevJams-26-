"""
Validates and coerces raw LLM text output into the strict
`LLMSafetyResponse` schema, with a bounded retry loop that re-prompts the
model with a correction hint if parsing/validation fails.
"""

from __future__ import annotations

from pydantic import ValidationError

from config.settings import settings
from llm.ollama_client import ollama_client
from models.llm_models import LLMSafetyResponse, LLMValidationResult
from utils.json_utils import safe_extract_json
from utils.logger import get_logger

logger = get_logger(__name__)

CORRECTION_SUFFIX = """

IMPORTANT: Your previous response could not be parsed as valid JSON matching the \
required schema. Respond again with ONLY a single valid JSON object, no markdown \
fences, no prose before or after."""


class LLMResponseValidator:
    """Orchestrates prompting Gemma and validating/repairing its JSON output."""

    async def generate_validated(self, prompt: str) -> LLMValidationResult:
        max_retries = settings.llm_max_retries
        current_prompt = prompt
        last_error: str | None = None
        last_raw = ""

        for attempt in range(1, max_retries + 1):
            try:
                raw_text = await ollama_client.generate(current_prompt)
            except Exception as exc:  # noqa: BLE001
                last_error = f"LLM call failed: {exc}"
                logger.warning("Attempt {}/{}: {}", attempt, max_retries, last_error)
                continue

            last_raw = raw_text
            parsed_dict = safe_extract_json(raw_text)

            if parsed_dict is None:
                last_error = "Could not extract JSON from LLM output"
                logger.warning("Attempt {}/{}: {}", attempt, max_retries, last_error)
                current_prompt = prompt + CORRECTION_SUFFIX
                continue

            try:
                validated = LLMSafetyResponse(**parsed_dict)
                return LLMValidationResult(
                    success=True,
                    response=validated,
                    raw_text=raw_text,
                    attempts=attempt,
                )
            except ValidationError as exc:
                last_error = f"Schema validation failed: {exc}"
                logger.warning("Attempt {}/{}: {}", attempt, max_retries, last_error)
                current_prompt = prompt + CORRECTION_SUFFIX
                continue

        logger.error("LLM response validation failed after {} attempts: {}", max_retries, last_error)
        return LLMValidationResult(
            success=False,
            response=self._fallback_response(),
            raw_text=last_raw,
            error=last_error,
            attempts=max_retries,
        )

    @staticmethod
    def _fallback_response() -> LLMSafetyResponse:
        """
        A safe fallback used only when the LLM completely fails to produce
        usable output. Errs toward caution: flags for human review rather
        than silently reporting 'safe'.
        """
        return LLMSafetyResponse(
            overall_status="LLM reasoning unavailable — manual review recommended",
            risk_level="moderate",
            confidence=0.0,
            reasoning=["LLM failed to produce a valid structured response after retries."],
            predicted_next_event="unknown",
            recommended_actions=["Review raw sensor data manually", "Check LLM service health"],
            alert_required=True,
        )


llm_response_validator = LLMResponseValidator()
