"""
Dashboard Broadcaster — fans out live pipeline events (Arduino frames,
mobile frames, LLM inference cycles, connection status changes) to any
number of connected dashboard WebSocket clients.

This is purely observational: it never influences pipeline behavior, so
wiring it into `arduino/serial_manager.py`, `services/mobile_gateway.py`,
and `services/pipeline.py` is additive and safe. If no dashboard client is
connected, `broadcast()` is a cheap no-op loop over an empty set.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

from utils.json_utils import dumps
from utils.logger import get_logger

logger = get_logger(__name__)


class DashboardBroadcaster:
    """Manages connected dashboard clients and event fan-out."""

    def __init__(self):
        self._connections: set[WebSocket] = set()

    @property
    def active_connections(self) -> int:
        return len(self._connections)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)
        logger.info("Dashboard client connected ({} active)", len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)
        logger.info("Dashboard client disconnected ({} active)", len(self._connections))

    async def emit(self, event_type: str, data: dict[str, Any]) -> None:
        """Broadcast a typed event envelope to every connected dashboard client."""
        if not self._connections:
            return

        envelope = {
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }
        payload = dumps(envelope)

        stale: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(payload)
            except Exception:  # noqa: BLE001
                stale.append(ws)

        for ws in stale:
            self._connections.discard(ws)

    async def listen(self, websocket: WebSocket) -> None:
        """Main loop for a single dashboard WebSocket connection (receive-only client)."""
        await self.connect(websocket)
        try:
            while True:
                # Dashboard clients are passive listeners; we just need to
                # detect disconnects. Ignore any inbound text (e.g. pings).
                await websocket.receive_text()
        except Exception:  # noqa: BLE001
            pass
        finally:
            self.disconnect(websocket)


# Process-wide singleton
dashboard_broadcaster = DashboardBroadcaster()
