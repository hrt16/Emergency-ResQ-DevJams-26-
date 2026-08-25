"""
Central application configuration.

Loads settings from environment variables / `.env` file using pydantic-settings.
All other modules should import `settings` from here rather than reading
`os.environ` directly, so configuration stays single-sourced and typed.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ---------- App ----------
    app_name: str = "EdgeAI-Safety-Backend"
    app_env: str = "development"
    log_level: str = "INFO"
    log_dir: str = "logs"

    # ---------- Server ----------
    host: str = "0.0.0.0"
    port: int = 8000

    # ---------- Arduino Serial (Optional / Disabled for Mobile Edge AI) ----------
    enable_arduino: bool = False
    arduino_serial_port: str = "COM3"
    arduino_baud_rate: int = 115200
    arduino_reconnect_interval_sec: float = 5.0
    arduino_read_timeout_sec: float = 2.0


    # ---------- Mobile WebSocket ----------
    mobile_ws_path: str = "/ws/mobile"

    # ---------- Database ----------
    database_url: str = "sqlite+aiosqlite:///./database/safety.db"

    # ---------- RAG / ChromaDB ----------
    chroma_persist_dir: str = "./rag/chroma_store"
    chroma_collection_name: str = "safety_knowledge"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    rag_top_k: int = 4

    # ---------- LLM (Ollama / Gemma) ----------
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "gemma3:4b"
    llm_temperature: float = 0.2
    llm_max_retries: int = 3
    llm_timeout_sec: float = 60.0

    # ---------- Risk / Decision Thresholds ----------
    risk_threshold_alert: float = 0.6
    risk_threshold_critical: float = 0.85
    default_buzzer_duration_ms: int = 5000

    # ---------- Memory ----------
    memory_max_incidents: int = 10
    memory_max_trend_points: int = 50

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def base_dir(self) -> Path:
        return Path(__file__).resolve().parent.parent


@lru_cache
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()


settings = get_settings()
