"""
Real-Time Edge Camera Stream Buffer & MJPEG Generator for VyapaarAI / EmergencyResQ.

Caches incoming live frames from mobile camera nodes and exposes an MJPEG video
stream endpoint (/video/stream) and snapshot endpoint (/video/latest-frame)
for web dashboards and backend operator viewing.
"""

from __future__ import annotations

import asyncio
import base64
import time
from typing import AsyncGenerator
from utils.logger import get_logger

logger = get_logger(__name__)


class CameraFeedManager:
    """Manages the latest camera frame buffer and MJPEG streaming sessions."""

    def __init__(self):
        self._latest_frame_bytes: bytes | None = None
        self._latest_frame_b64: str | None = None
        self._node_id: str = "N-104"
        self._device_id: str = "hydra_edge_01"
        self._last_updated: float = 0.0
        self._new_frame_event = asyncio.Event()

    def update_frame(self, frame_b64: str, node_id: str = "N-104", device_id: str = "hydra_edge_01") -> None:
        """Receives Base64 encoded JPEG from mobile WebSocket and decodes to raw JPEG bytes."""
        try:
            # Strip data URL prefix if present
            clean_b64 = frame_b64
            if "base64," in clean_b64:
                clean_b64 = clean_b64.split("base64,")[1]

            jpeg_bytes = base64.b64decode(clean_b64)
            self._latest_frame_bytes = jpeg_bytes
            self._latest_frame_b64 = clean_b64
            self._node_id = node_id
            self._device_id = device_id
            self._last_updated = time.time()
            self._new_frame_event.set()
        except Exception as exc:
            logger.debug("Failed to decode camera frame: {}", exc)

    def get_latest_jpeg_bytes(self) -> bytes | None:
        return self._latest_frame_bytes

    def get_latest_b64(self) -> str | None:
        return self._latest_frame_b64

    def get_metadata(self) -> dict:
        return {
            "node_id": self._node_id,
            "device_id": self._device_id,
            "last_updated": self._last_updated,
            "is_live": (time.time() - self._last_updated) < 5.0,
        }

    async def mjpeg_stream_generator(self) -> AsyncGenerator[bytes, None]:
        """Asynchronously yields multipart MJPEG frames for HTTP video streaming."""
        while True:
            try:
                # Wait for next frame or timeout after 500ms
                await asyncio.wait_for(self._new_frame_event.wait(), timeout=0.5)
                self._new_frame_event.clear()
            except asyncio.TimeoutError:
                pass

            frame = self._latest_frame_bytes
            if frame:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Content-Length: " + str(len(frame)).encode("ascii") + b"\r\n\r\n"
                    + frame
                    + b"\r\n"
                )
            else:
                # Yield placeholder 1x1 black frame if no frame received yet
                await asyncio.sleep(0.1)


# Global singleton camera feed manager
camera_feed_manager = CameraFeedManager()
