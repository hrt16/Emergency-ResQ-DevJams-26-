"""
Async client wrapper for calling the local Gemma model via Ollama.
Handles timeouts and low-level errors; JSON structure validation is
handled separately in `llm/response_validator.py`.
"""

from __future__ import annotations

import asyncio

from ollama import AsyncClient

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class OllamaLLMClient:
    """Thin async wrapper around the Ollama Python client for Gemma."""

    def __init__(self):
        self.client = AsyncClient(host=settings.ollama_host)
        self.model = settings.ollama_model
        self.timeout = settings.llm_timeout_sec

    async def generate(self, prompt: str) -> str:
        """Send a prompt to Gemma and return the raw text response."""
        try:
            response = await asyncio.wait_for(
                self.client.generate(
                    model=self.model,
                    prompt=prompt,
                    format="json",  # Forces Ollama to output valid JSON
                    options={"temperature": settings.llm_temperature},
                    stream=False,
                ),
                timeout=self.timeout,
            )
            return response.get("response", "") if isinstance(response, dict) else str(response)
        except asyncio.TimeoutError:
            logger.error("LLM generation timed out after {}s", self.timeout)
            raise
        except Exception as exc:  # noqa: BLE001
            logger.error("LLM generation failed: {}", exc)
            raise


# CRITICAL: This line instantiates the client instance that other modules import!
ollama_client = OllamaLLMClient()