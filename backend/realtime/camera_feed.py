"""
Real-Time Edge Camera Stream Buffer & MJPEG Generator for VyapaarAI / EmergencyResQ.

Caches incoming live frames from mobile camera nodes and exposes an MJPEG video
stream endpoint (/video/stream) and snapshot endpoint (/video/latest-frame)
for web dashboards and backend operator viewing.
"""

from __future__ import annotations

import asyncio
import base64
import io
import time
from typing import AsyncGenerator
from PIL import Image, ImageDraw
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

    def _generate_standby_frame(self) -> bytes:
        """Generates an animated tactical thermal scanner frame for dashboard standby."""
        w, h = 640, 360
        img = Image.new("RGB", (w, h), color=(10, 15, 20))
        draw = ImageDraw.Draw(img)

        # Scanning line animation based on current time
        t = time.time()
        scan_y = int((t * 120) % h)

        # Grid lines
        for y_pos in range(0, h, 40):
            draw.line([(0, y_pos), (w, y_pos)], fill=(18, 28, 38), width=1)
        for x_pos in range(0, w, 40):
            draw.line([(x_pos, 0), (x_pos, h)], fill=(18, 28, 38), width=1)

        # Scan sweep line
        draw.line([(0, scan_y), (w, scan_y)], fill=(0, 243, 255), width=2)
        if scan_y > 4:
            draw.line([(0, scan_y - 2), (w, scan_y - 2)], fill=(0, 180, 200), width=1)

        # Corner HUD brackets
        b_len = 24
        draw.line([(15, 15), (15 + b_len, 15)], fill=(0, 243, 255), width=2)
        draw.line([(15, 15), (15, 15 + b_len)], fill=(0, 243, 255), width=2)

        draw.line([(w - 15, 15), (w - 15 - b_len, 15)], fill=(0, 243, 255), width=2)
        draw.line([(w - 15, 15), (w - 15, 15 + b_len)], fill=(0, 243, 255), width=2)

        draw.line([(15, h - 15), (15 + b_len, h - 15)], fill=(0, 243, 255), width=2)
        draw.line([(15, h - 15), (15, h - 15 - b_len)], fill=(0, 243, 255), width=2)

        draw.line([(w - 15, h - 15), (w - 15 - b_len, h - 15)], fill=(0, 243, 255), width=2)
        draw.line([(w - 15, h - 15), (w - 15, h - 15 - b_len)], fill=(0, 243, 255), width=2)

        # Center reticle
        cx, cy = w // 2, h // 2
        draw.line([(cx - 15, cy), (cx + 15, cy)], fill=(0, 243, 255), width=1)
        draw.line([(cx, cy - 15), (cx, cy + 15)], fill=(0, 243, 255), width=1)
        draw.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], outline=(0, 243, 255), width=1)

        # HUD Status text
        now_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        draw.text((25, 25), "EMERGENCY-RESQ // EDGE VISION FEED", fill=(0, 243, 255))
        draw.text((25, 45), f"NODE: {self._node_id}  |  STATUS: ACTIVE SCAN", fill=(16, 185, 129))
        draw.text((25, h - 35), f"TIMECODE: {now_str}", fill=(148, 163, 184))
        draw.text((w - 200, h - 35), "OPTICAL / THERMAL HUD", fill=(0, 243, 255))

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=75)
        return buf.getvalue()

    def get_latest_jpeg_bytes(self) -> bytes:
        if self._latest_frame_bytes and (time.time() - self._last_updated) < 5.0:
            return self._latest_frame_bytes
        return self._generate_standby_frame()

    def get_latest_b64(self) -> str:
        if self._latest_frame_b64 and (time.time() - self._last_updated) < 5.0:
            return self._latest_frame_b64
        standby_bytes = self._generate_standby_frame()
        return base64.b64encode(standby_bytes).decode("ascii")

    def get_metadata(self) -> dict:
        is_live = (time.time() - self._last_updated) < 5.0
        return {
            "node_id": self._node_id,
            "device_id": self._device_id,
            "last_updated": self._last_updated,
            "is_live": is_live,
            "stream_url": "/video/stream",
        }

    async def mjpeg_stream_generator(self) -> AsyncGenerator[bytes, None]:
        """Asynchronously yields multipart MJPEG frames for HTTP video streaming."""
        while True:
            # Check if live frame received or yield standby animation
            if self._latest_frame_bytes and (time.time() - self._last_updated) < 5.0:
                frame = self._latest_frame_bytes
                await asyncio.sleep(0.066)  # ~15 FPS
            else:
                frame = self._generate_standby_frame()
                await asyncio.sleep(0.1)  # 10 FPS for standby

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n"
                b"Content-Length: " + str(len(frame)).encode("ascii") + b"\r\n\r\n"
                + frame
                + b"\r\n"
            )


# Global singleton camera feed manager
camera_feed_manager = CameraFeedManager()
