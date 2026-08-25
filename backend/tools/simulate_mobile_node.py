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
import websockets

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
    device_id: str = "mobile-node-01",
    scenario: str = "fire_evacuation",
    interval_ms: int = 500,
    count: int = 20,
):
    print(f"\n[Mobile Edge Node {device_id}] Connecting to {server_url} (Scenario: {scenario})...")

    async with websockets.connect(server_url) as ws:
        print(f"[Mobile Edge Node {device_id}] Connected! Streaming frames every {interval_ms}ms...\n")

        for frame_idx in range(1, count + 1):
            now_iso = datetime.now(timezone.utc).isoformat()

            if scenario == "fire_evacuation":
                # Frame progression: starts normal, detects trapped human, then fire outbreak
                if frame_idx < 4:
                    node_id = "N-104"
                    person_detected, person_count = True, 1
                    fire_detected, smoke_detected = False, False
                    audio_state = evaluate_cash_rule("Aaj 300 rupaye cash mila")
                elif frame_idx < 10:
                    node_id = "N-104"
                    person_detected, person_count = True, 2
                    fire_detected, smoke_detected = False, True
                    audio_state = evaluate_cash_rule("Dhua aa raha hai bahar se")
                else:
                    node_id = "N-102"
                    person_detected, person_count = False, 0
                    fire_detected, smoke_detected = True, True
                    audio_state = evaluate_cash_rule("Emergency fire in hallway alpha")

            elif scenario == "cash_prompt_rule":
                node_id = "N-104"
                person_detected, person_count = True, 1
                fire_detected, smoke_detected = False, False
                # Frame 1 has no cash word -> prompt triggered. Frame 2 resolves to CASH.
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
            labels = []
            if person_detected:
                labels.append("human")
                boxes.append({
                    "xmin": 0.2, "ymin": 0.1, "xmax": 0.5, "ymax": 0.9,
                    "class_id": 0, "class_name": "human", "confidence": 0.92,
                })
            if fire_detected:
                labels.append("fire")
                boxes.append({
                    "xmin": 0.6, "ymin": 0.3, "xmax": 0.9, "ymax": 0.8,
                    "class_id": 1, "class_name": "fire", "confidence": 0.95,
                })
            if smoke_detected:
                labels.append("smoke")
                boxes.append({
                    "xmin": 0.1, "ymin": 0.0, "xmax": 0.9, "ymax": 0.5,
                    "class_id": 2, "class_name": "smoke", "confidence": 0.88,
                })

            payload = {
                "device_id": device_id,
                "node_id": node_id,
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
                "audio_state": audio_state,
                "gps": {"latitude": 28.6139, "longitude": 77.2090, "accuracy_m": 3.5},
                "imu": {"accel_x": 0.1, "accel_y": -0.2, "accel_z": 9.8, "speed_m_s": 1.2},
                "timestamp": now_iso,
            }

            await ws.send(json.dumps(payload))
            print(
                f"[Frame {frame_idx:02d}] Sent Node={node_id} | Victims={person_count} | "
                f"Fire={fire_detected} | Smoke={smoke_detected} | "
                f"CashRulePrompt={audio_state['promptTriggered'] if 'promptTriggered' in audio_state else audio_state.get('prompt_triggered', False)}"
            )

            await asyncio.sleep(interval_ms / 1000.0)

        print("\nSimulation complete.")


def main():
    parser = argparse.ArgumentParser(description="VyapaarAI Mobile Edge Node Simulator")
    parser.add_argument("--url", type=str, default="ws://localhost:8000/ws/mobile", help="WebSocket URL")
    parser.add_argument("--device", type=str, default="mobile-node-01", help="Device ID")
    parser.add_argument("--scenario", type=str, default="fire_evacuation", choices=["fire_evacuation", "cash_prompt_rule", "normal"])
    parser.add_argument("--interval", type=int, default=500, help="Interval in ms")
    parser.add_argument("--count", type=int, default=15, help="Number of frames to send")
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
