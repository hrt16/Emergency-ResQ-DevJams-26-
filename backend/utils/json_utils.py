"""
JSON helper utilities built on top of `orjson` for speed, plus safe
extraction helpers for parsing LLM output that may be wrapped in markdown
code fences or contain leading/trailing prose.
"""

from __future__ import annotations

import re
from typing import Any

import orjson

_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def dumps(obj: Any) -> str:
    """Serialize a Python object to a JSON string."""
    return orjson.dumps(obj).decode("utf-8")


def dumps_pretty(obj: Any) -> str:
    """Serialize a Python object to a pretty-printed JSON string."""
    return orjson.dumps(obj, option=orjson.OPT_INDENT_2).decode("utf-8")


def loads(raw: str | bytes) -> Any:
    """Parse a JSON string/bytes into a Python object."""
    return orjson.loads(raw)


def safe_extract_json(text: str) -> dict[str, Any] | None:
    """
    Attempt to extract a valid JSON object from arbitrary LLM text output.

    Handles:
      - Pure JSON
      - JSON wrapped in ```json ... ``` code fences
      - JSON embedded within surrounding prose

    Returns None if no valid JSON object could be parsed.
    """
    if not text:
        return None

    candidates = []

    fence_match = _CODE_FENCE_RE.search(text)
    if fence_match:
        candidates.append(fence_match.group(1))

    candidates.append(text)

    block_match = _JSON_BLOCK_RE.search(text)
    if block_match:
        candidates.append(block_match.group(0))

    for candidate in candidates:
        try:
            parsed = orjson.loads(candidate.strip())
            if isinstance(parsed, dict):
                return parsed
        except orjson.JSONDecodeError:
            continue

    return None
