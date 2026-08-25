"""
Pytest configuration — ensures the backend root is on sys.path so tests
can import modules like `fusion.fusion_engine` without installing the
package, and sets test-friendly environment defaults.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_safety.db")
os.environ.setdefault("CHROMA_PERSIST_DIR", "./test_chroma_store")
