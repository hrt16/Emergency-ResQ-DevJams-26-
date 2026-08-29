"""
High-Performance WebSocket Hub & Edge Ingestion Gateway for VyapaarAI / EmergencyResQ.

Manages bidirectional real-time communication between multiple Mobile Edge AI nodes (Hydra)
and the Laptop Control Node. Ingests 10-15 FPS telemetry, evaluates dynamic Dijkstra routing
and Ollama RAG emergency directives, and pushes real-time feedback back to mobile screens.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any
from fastapi import WebSocket, WebSocketDisconnect

from models.mobile_models import MobileAIPayload, EvacuationDirectiveResponse
from rag.emergency_llm import emergency_decision_engine
from realtime.broadcaster import dashboard_broadcaster
from utils.json_utils import loads
from utils.logger import get_logger

logger = get_logger(__name__)


class WebSocketHub:
    """Manages active edge connections and executes real-time bidirectional feedback loops."""

    def __init__(self, payload_queue: asyncio.Queue[MobileAIPayload] | None = None):
        self.payload_queue = payload_queue or asyncio.Queue()
        self._edge_connections: set[WebSocket] = set()
        self._dashboard_connections: set[WebSocket] = set()

    async def connect_edge(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._edge_connections.add(websocket)
        logger.success("Edge node connected ({} active edge nodes)", len(self._edge_connections))
        await dashboard_broadcaster.emit(
            "mobile_status",
            {"connected": True, "active_clients": len(self._edge_connections)},
        )

    def disconnect_edge(self, websocket: WebSocket) -> None:
        self._edge_connections.discard(websocket)
        logger.info("Edge node disconnected ({} active edge nodes)", len(self._edge_connections))
        asyncio.ensure_future(
            dashboard_broadcaster.emit(
                "mobile_status",
                {"connected": len(self._edge_connections) > 0, "active_clients": len(self._edge_connections)},
            )
        )

    async def listen_edge(self, websocket: WebSocket) -> None:
        """Main bidirectional receive-and-respond loop for an edge camera node."""
        await self.connect_edge(websocket)
        try:
            while True:
                raw_text = await websocket.receive_text()
                await self._process_edge_frame(raw_text, websocket)
        except WebSocketDisconnect:
            pass
        except Exception as exc:
            logger.error("Edge WebSocket connection error: {}", exc)
        finally:
            self.disconnect_edge(websocket)

    async def _process_edge_frame(self, raw_text: str, websocket: WebSocket) -> None:
        t_start = time.perf_counter()

        # 1. Parse JSON into MobileAIPayload
        try:
            data = loads(raw_text)
        except Exception as exc:
            logger.warning("Malformed JSON from edge client: {}", exc)
            return

        try:
            payload = MobileAIPayload(**data)
        except Exception as exc:
            logger.warning("Payload validation error: {} ({})", data, exc)
            return

        # 2. Put onto pipeline bounded frame-dropping queue (drops stale frame if full)
        if self.payload_queue:
            if self.payload_queue.full():
                try:
                    self.payload_queue.get_nowait()
                except (asyncio.QueueEmpty, ValueError):
                    pass
            try:
                self.payload_queue.put_nowait(payload)
            except asyncio.QueueFull:
                pass

        # 3. Real-Time Emergency Evaluation & Feedback Loop
        directive = await emergency_decision_engine.evaluate_emergency(
            node_id=payload.node_id,
            human_count=payload.person_count,
            fire_detected=payload.fire_detected,
            smoke_detected=payload.smoke_detected,
            use_llm=False,  # Sub-10ms response for streaming loop; full LLM briefs run in background pipeline
        )

        response_payload = EvacuationDirectiveResponse(
            warning_level=directive.warning_level,
            rescue_path=directive.rescue_path,
            actionable_instructions=directive.actionable_instructions,
            trapped_occupants_count=directive.trapped_occupants_count,
            destination_exit=directive.destination_exit,
            timestamp=int(time.time()),
        )

        # 4. Push directive back to edge node over WebSocket
        try:
            await websocket.send_json(response_payload.model_dump())
        except Exception as exc:
            logger.debug("Failed to send directive to edge node: {}", exc)

        # 5. Broadcast to dashboard operators
        latency_ms = (time.perf_counter() - t_start) * 1000.0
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
                "directive": response_payload.model_dump(),
                "edge_latency_ms": round(latency_ms, 2),
                "timestamp": payload.timestamp.isoformat(),
            },
        )

    async def broadcast_directive_to_all(self, directive_data: dict[str, Any]) -> None:
        """Broadcasts high-priority alert or evacuation order to all active edge screens."""
        stale = []
        for ws in self._edge_connections:
            try:
                await ws.send_json(directive_data)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self._edge_connections.discard(ws)


# Global singleton hub
websocket_hub = WebSocketHub()
