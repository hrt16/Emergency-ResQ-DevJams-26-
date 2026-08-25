"""
Centralized logging configuration using Loguru.

Import `get_logger(__name__)` in any module to obtain a bound logger that
writes to both stdout and rotating log files under `LOG_DIR`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from config.settings import settings

_configured = False


def _configure() -> None:
    global _configured
    if _configured:
        return

    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    logger.remove()  # remove default handler

    logger.add(
        sys.stdout,
        level=settings.log_level,
        colorize=True,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )

    logger.add(
        log_dir / "backend_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        rotation="00:00",
        retention="14 days",
        compression="zip",
        enqueue=True,
        backtrace=True,
        diagnose=False,
    )

    logger.add(
        log_dir / "errors_{time:YYYY-MM-DD}.log",
        level="ERROR",
        rotation="00:00",
        retention="30 days",
        enqueue=True,
        backtrace=True,
        diagnose=False,
    )

    _configured = True


def get_logger(name: str):
    """Return a Loguru logger bound with the calling module's name."""
    _configure()
    return logger.bind(module=name)
