"""
Mobile Edge Sensor Node Simulator for VyapaarAI / EmergencyResQ.

Simulates a mobile edge device streaming YOLO inference detections (human, fire, smoke),
IMU movement, floor coordinate grid node IDs, and voice audio/cash events to the local
FastAPI backend over WebSocket at 500ms intervals.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
from datetime import datetime, timezone
import base64
import io
from PIL import Image, ImageDraw
import websockets

def generate_synthetic_camera_frame(node_id: str, fire: bool, smoke: bool, victims: int) -> str:
    """Generates a synthetic 480x270 tactical camera JPEG frame encoded in Base64."""
    img = Image.new("RGB", (480, 270), color=(20, 25, 30))
    draw = ImageDraw.Draw(img)

    # Floor and wall grid lines
    draw.line([(0, 180), (480, 180)], fill=(40, 50, 60), width=2)
    draw.line([(80, 180), (0, 270)], fill=(35, 45, 55), width=2)
    draw.line([(400, 180), (480, 270)], fill=(35, 45, 55), width=2)

    # Room corridor doorway
    draw.rectangle([190, 70, 290, 180], outline=(60, 80, 100), width=2, fill=(10, 15, 20))

    # Render humans
    for i in range(min(victims, 3)):
        cx = 140 + i * 100
        # Body and head
        draw.ellipse([cx - 15, 80, cx + 15, 110], fill=(0, 243, 255))
        draw.rectangle([cx - 18, 110, cx + 18, 175], fill=(0, 200, 220))

    # Render smoke overlay
    if smoke:
        for _ in range(8):
            sx = random.randint(50, 430)
            sy = random.randint(20, 120)
            sr = random.randint(30, 60)
            draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(120, 115, 105))

    # Render fire
    if fire:
        draw.polygon([(320, 180), (350, 100), (365, 130), (380, 85), (410, 180)], fill=(255, 60, 0))
        draw.polygon([(340, 180), (360, 120), (375, 140), (390, 180)], fill=(255, 200, 0))

    # HUD timestamp & node watermark
    draw.text((15, 15), f"CAM-EDGE // NODE: {node_id}", fill=(0, 243, 255))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=65)
    return base64.b64encode(buf.getvalue()).decode("ascii")

CASH_REGEX = re.compile(r"\b(cash|nakad|rokad|roka|cash mila|cash diya)\b", re.IGNORECASE)
TRANSACTION_REGEX = re.compile(r"\b(rupaye|rupees|rs|payment|paisa|mila|diya|received)\b", re.IGNORECASE)


def evaluate_cash_rule(transcript: str) -> dict:
    """Simulates on-device Cash-Rule logic."""
    has_cash = bool(CASH_REGEX.search(transcript))
    has_tx = bool(TRANSACTION_REGEX.search(transcript))

    if has_cash:
        return {
            "transcript": transcript,
            "is_cash_confirmed": True,
            "prompt_triggered": False,
            "payment_mode": "CASH",
        }
    elif has_tx:
        # Lacks explicit cash -> triggers interactive confirmation prompt!
        return {
            "transcript": transcript,
            "is_cash_confirmed": False,
            "prompt_triggered": True,
            "payment_mode": "UNSPECIFIED",
        }
    else:
        return {
            "transcript": transcript,
            "is_cash_confirmed": False,
            "prompt_triggered": False,
            "payment_mode": "UNSPECIFIED",
        }


async def run_simulator(
    server_url: str = "ws://localhost:8000/ws/mobile",
    device_id: str = "hydra_edge_01",
    scenario: str = "fire_evacuation",
    interval_ms: int = 200,
    count: int = 15,
):
    print(f"\n[Mobile Edge Node {device_id}] Connecting to {server_url} (Scenario: {scenario})...")

    async with websockets.connect(server_url) as ws:
        print(f"[Mobile Edge Node {device_id}] Connected! Streaming edge frames every {interval_ms}ms...\n")

        for frame_idx in range(1, count + 1):
            now_iso = datetime.now(timezone.utc).isoformat()

            if scenario == "fire_evacuation":
                # Frame progression: starts normal, detects trapped human, then fire outbreak
                if frame_idx < 3:
                    node_id = "N-104"
                    person_detected, person_count = True, 1
                    fire_detected, smoke_detected = False, False
                    audio_state = evaluate_cash_rule("Aaj 300 rupaye cash mila")
                elif frame_idx < 8:
                    node_id = "N-104"
                    person_detected, person_count = True, 3
                    fire_detected, smoke_detected = False, True
                    audio_state = evaluate_cash_rule("Smoke filling the hallway")
                else:
                    node_id = "N-102"
                    person_detected, person_count = True, 2
                    fire_detected, smoke_detected = True, True
                    audio_state = evaluate_cash_rule("Fire hazard near Corridor Alpha North")

            elif scenario == "cash_prompt_rule":
                node_id = "N-104"
                person_detected, person_count = True, 1
                fire_detected, smoke_detected = False, False
                if frame_idx % 2 == 1:
                    audio_state = evaluate_cash_rule("Customer paid 500 rupees")
                else:
                    audio_state = evaluate_cash_rule("Customer paid 500 rupees in cash")

            else:  # normal
                node_id = "N-101"
                person_detected, person_count = True, 1
                fire_detected, smoke_detected = False, False
                audio_state = evaluate_cash_rule("Store open normal")

            # Generate YOLO bounding boxes
            boxes = []
            detections = []
            labels = []
            if person_detected:
                labels.append("human")
                boxes.append({
                    "xmin": 0.2, "ymin": 0.1, "xmax": 0.5, "ymax": 0.9,
                    "class_id": 0, "class_name": "human", "confidence": 0.92,
                    "track_id": 1
                })
                detections.append({
                    "class": "human", "confidence": 0.92,
                    "bbox": [0.2, 0.1, 0.5, 0.9],
                    "track_id": 1
                })
            if fire_detected:
                labels.append("fire")
                boxes.append({
                    "xmin": 0.6, "ymin": 0.3, "xmax": 0.9, "ymax": 0.8,
                    "class_id": 1, "class_name": "fire", "confidence": 0.95,
                    "track_id": 2
                })
                detections.append({
                    "class": "fire", "confidence": 0.95,
                    "bbox": [0.6, 0.3, 0.9, 0.8],
                    "track_id": 2
                })
            if smoke_detected:
                labels.append("smoke")
                boxes.append({
                    "xmin": 0.1, "ymin": 0.0, "xmax": 0.9, "ymax": 0.5,
                    "class_id": 2, "class_name": "smoke", "confidence": 0.88,
                    "track_id": 3
                })
                detections.append({
                    "class": "smoke", "confidence": 0.88,
                    "bbox": [0.1, 0.0, 0.9, 0.5],
                    "track_id": 3
                })

            payload = {
                "node_id": node_id,
                "timestamp": int(datetime.now(timezone.utc).timestamp()),
                "zone_id": f"Floor_1_{node_id}",
                "metrics": {
                    "human_count": person_count,
                    "fire_detected": fire_detected,
                    "smoke_detected": smoke_detected,
                },
                "detections": detections,
                "person_detected": person_detected,
                "person_count": person_count,
                "fire_detected": fire_detected,
                "smoke_detected": smoke_detected,
                "fall_detected": False,
                "fall_confidence": 0.0,
                "motion_speed": round(random.uniform(0.5, 2.0), 2),
                "camera_labels": labels,
                "detection_confidence": 0.92 if labels else 0.5,
                "bounding_boxes": boxes,
                "frame_base64": generate_synthetic_camera_frame(node_id, fire_detected, smoke_detected, person_count),
                "audio_state": audio_state,
                "gps": {"latitude": 28.6139, "longitude": 77.2090, "accuracy_m": 3.5},
                "imu": {"accel_x": 0.1, "accel_y": -0.2, "accel_z": 9.8, "speed_m_s": 1.2},
            }

            # Send frame to laptop node
            await ws.send(json.dumps(payload))

            # Receive live feedback directive from laptop node
            try:
                raw_resp = await asyncio.wait_for(ws.recv(), timeout=0.15)
                resp = json.loads(raw_resp)
                warning = resp.get("warning_level", "UNKNOWN")
                instructions = resp.get("actionable_instructions", "")
                path = resp.get("rescue_path", [])
                print(
                    f"[Frame {frame_idx:02d}] Sent Node={node_id} | Victims={person_count} | Fire={fire_detected} | "
                    f"Feedback: [{warning}] Route={' -> '.join(path)} | Directive: \"{instructions}\""
                )
            except asyncio.TimeoutError:
                print(f"[Frame {frame_idx:02d}] Sent Node={node_id} | Victims={person_count} | Fire={fire_detected}")

            await asyncio.sleep(interval_ms / 1000.0)

        print("\nSimulation complete. All edge frames successfully streamed.")


def main():
    parser = argparse.ArgumentParser(description="VyapaarAI Mobile Edge Node Simulator")
    parser.add_argument("--url", type=str, default="ws://localhost:8000/ws/mobile", help="WebSocket URL")
    parser.add_argument("--device", type=str, default="hydra_edge_01", help="Device ID")
    parser.add_argument("--scenario", type=str, default="fire_evacuation", choices=["fire_evacuation", "cash_prompt_rule", "normal"])
    parser.add_argument("--interval", type=int, default=200, help="Interval in ms")
    parser.add_argument("--count", type=int, default=10, help="Number of frames to send")
    args = parser.parse_args()

    asyncio.run(
        run_simulator(
            server_url=args.url,
            device_id=args.device,
            scenario=args.scenario,
            interval_ms=args.interval,
            count=args.count,
        )
    )


if __name__ == "__main__":
    main()

