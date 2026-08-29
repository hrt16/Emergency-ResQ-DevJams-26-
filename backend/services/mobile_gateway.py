"""
WebSocket gateway that accepts live AI inference JSON from the mobile
application, validates it, and pushes it onto an asyncio.Queue for the
Fusion Engine to consume. Supports multiple concurrent mobile clients and
automatic cleanup on disconnect.
"""

from __future__ import annotations

import asyncio

from fastapi import WebSocket, WebSocketDisconnect  # noqa: F401 (re-exported for type hints)

from models.mobile_models import MobileAIPayload
from realtime.broadcaster import dashboard_broadcaster
from utils.json_utils import loads
from utils.logger import get_logger

logger = get_logger(__name__)


class MobileWebSocketGateway:
    """Manages connected mobile WebSocket clients and inbound payload parsing."""

    def __init__(self, payload_queue: asyncio.Queue[MobileAIPayload]):
        self.payload_queue = payload_queue
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)
        logger.success("Mobile client connected ({} active)", len(self._connections))
        await dashboard_broadcaster.emit(
            "mobile_status", {"connected": True, "active_clients": len(self._connections)}
        )

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)
        logger.info("Mobile client disconnected ({} active)", len(self._connections))
        asyncio.ensure_future(
            dashboard_broadcaster.emit(
                "mobile_status",
                {"connected": len(self._connections) > 0, "active_clients": len(self._connections)},
            )
        )

    async def listen(self, websocket: WebSocket) -> None:
        """Main receive loop for a single mobile WebSocket connection."""
        await self.connect(websocket)
        try:
            while True:
                raw_text = await websocket.receive_text()
                await self._handle_message(raw_text, websocket)
        except WebSocketDisconnect:
            pass
        except Exception as exc:  # noqa: BLE001
            logger.error("Mobile WebSocket error: {}", exc)
        finally:
            self.disconnect(websocket)

    async def _handle_message(self, raw_text: str, websocket: WebSocket) -> None:
        try:
            data = loads(raw_text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Invalid JSON from mobile client: {}", exc)
            await self._safe_send_error(websocket, "invalid_json")
            return

        try:
            payload = MobileAIPayload(**data)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Malformed mobile AI payload: {} ({})", data, exc)
            await self._safe_send_error(websocket, "validation_error")
            return

        # Asynchronous bounded frame-dropping queue: drop stale frame if queue is full
        if self.payload_queue.full():
            try:
                self.payload_queue.get_nowait()
            except (asyncio.QueueEmpty, ValueError):
                pass
        try:
            self.payload_queue.put_nowait(payload)
        except asyncio.QueueFull:
            pass

        frame_b64 = getattr(payload, "frame_base64", None) or getattr(payload, "image_base64", None) or data.get("frame_base64") or data.get("image_base64")
        if frame_b64:
            from realtime.camera_feed import camera_feed_manager
            camera_feed_manager.update_frame(
                frame_b64=frame_b64,
                node_id=payload.node_id or "N-104",
                device_id=payload.device_id or "hydra_edge_01",
            )

        await dashboard_broadcaster.emit(
            "mobile_event",
            {
                "raw": data,
                "parsed": payload.model_dump(exclude={"raw"}, mode="json"),
                "timestamp": payload.timestamp.isoformat(),
            },
        )

    @staticmethod
    async def _safe_send_error(websocket: WebSocket, reason: str) -> None:
        try:
            await websocket.send_json({"error": reason})
        except Exception:  # noqa: BLE001
            pass

    async def broadcast(self, message: dict) -> None:
        """Optionally broadcast a message (e.g. alert) to all connected mobile clients."""
        stale = []
        for ws in self._connections:
            try:
                await ws.send_json(message)
            except Exception:  # noqa: BLE001
                stale.append(ws)
        for ws in stale:
            self._connections.discard(ws)
