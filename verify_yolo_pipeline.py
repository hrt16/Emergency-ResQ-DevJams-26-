"""
Pipeline Verification & Edge Inference Script for 6-Class Safety & Hazard Model.

Loads trained PyTorch (.pt), ONNX (.onnx), or TFLite (.tflite) weights,
passes a test image containing PPE-compliant personnel and fire/smoke hazards,
executes inference + Non-Maximum Suppression, and prints formatted detections.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

# Set utf-8 stdout encoding for clean console logs
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

UNIFIED_CLASSES = [
    "face",
    "safety_goggles",
    "safety_suit",
    "helmet",
    "fire",
    "smoke",
]

CLASS_COLORS = {
    "face": (255, 204, 153),
    "safety_goggles": (51, 204, 255),
    "safety_suit": (255, 153, 51),
    "helmet": (255, 255, 51),
    "fire": (255, 51, 51),
    "smoke": (160, 160, 160),
}


class SafetyPipelineVerifier:
    """
    Validates end-to-end edge vision inference across PyTorch, ONNX, and TFLite engines.
    """

    def __init__(self, model_path: str | Path):
        self.model_path = Path(model_path).resolve()
        if not self.model_path.exists():
            raise FileNotFoundError(f"Model weights not found at {self.model_path}")
        self.format = self.model_path.suffix.lower()

    def generate_test_image(self, output_path: str | Path = "./runs/verify/test_hazard_scene.jpg") -> Path:
        """
        Synthesizes a realistic industrial test scene with a worker wearing PPE
        (helmet, goggles, safety suit, face) located near an active flame and smoke column.
        """
        from PIL import Image, ImageDraw, ImageFilter
        import numpy as np

        output_path = Path(output_path).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        img_size = 640
        # Industrial corridor background
        bg_array = np.zeros((img_size, img_size, 3), dtype=np.uint8)
        bg_array[:, :] = [45, 50, 60]
        noise = np.random.randint(-10, 10, (img_size, img_size, 3), dtype=np.int16)
        bg_array = np.clip(bg_array.astype(np.int16) + noise, 0, 255).astype(np.uint8)

        img = Image.fromarray(bg_array)
        draw = ImageDraw.Draw(img)

        # Draw structural perspective
        draw.line([0, 480, 640, 480], fill=(70, 75, 85), width=4)
        draw.line([120, 0, 120, 480], fill=(30, 35, 40), width=6)
        draw.line([520, 0, 520, 480], fill=(30, 35, 40), width=6)

        # 1. Smoke (Top right)
        draw.ellipse([340, 80, 580, 280], fill=(130, 135, 145), outline=(170, 175, 185), width=2)
        draw.ellipse([400, 140, 600, 320], fill=(110, 115, 125), outline=(160, 165, 175), width=2)

        # 2. Fire (Below smoke)
        draw.chord([400, 260, 540, 440], 0, 360, fill=(245, 60, 15), outline=(255, 210, 0), width=4)
        draw.ellipse([430, 310, 510, 420], fill=(255, 230, 50))

        # 3. PPE Worker (Left / Center)
        x1, y1, x2, y2 = 140, 160, 300, 520
        w, h = x2 - x1, y2 - y1

        # Suit (Class 2)
        draw.rectangle([x1, y1 + int(h * 0.32), x2, y2], fill=(255, 102, 0), outline=(255, 255, 255), width=3)
        draw.rectangle([x1 + 4, y1 + int(h * 0.45), x2 - 4, y1 + int(h * 0.48)], fill=(220, 220, 230))
        draw.rectangle([x1 + 4, y1 + int(h * 0.65), x2 - 4, y1 + int(h * 0.68)], fill=(220, 220, 230))

        # Face (Class 0)
        face_x1, face_y1 = x1 + int(w * 0.24), y1 + int(h * 0.12)
        face_x2, face_y2 = x2 - int(w * 0.24), face_y1 + int(h * 0.22)
        draw.ellipse([face_x1, face_y1, face_x2, face_y2], fill=(230, 195, 165))

        # Safety Goggles (Class 1)
        draw.rectangle([face_x1 + 4, face_y1 + 10, face_x2 - 4, face_y1 + 26], fill=(50, 70, 100), outline=(20, 20, 20), width=2)
        draw.ellipse([face_x1 + 6, face_y1 + 12, face_x1 + 32, face_y1 + 24], fill=(130, 200, 245))
        draw.ellipse([face_x2 - 32, face_y1 + 12, face_x2 - 6, face_y1 + 24], fill=(130, 200, 245))

        # Helmet (Class 3)
        draw.chord([x1 + 10, y1, x2 - 10, y1 + int(h * 0.20)], 180, 360, fill=(255, 215, 0), outline=(30, 30, 30), width=2)

        img = img.filter(ImageFilter.SMOOTH_MORE)
        img.save(output_path, "JPEG", quality=95)
        print(f"[✓] Generated realistic verification test image -> {output_path}")
        return output_path

    def run_inference_pytorch(self, img_path: Path, conf_threshold: float = 0.25) -> List[Dict[str, Any]]:
        """Runs inference via Ultralytics YOLO PyTorch backend."""
        from ultralytics import YOLO

        model = YOLO(str(self.model_path))
        t0 = time.perf_counter()
        results = model.predict(source=str(img_path), conf=conf_threshold, verbose=False)
        latency_ms = (time.perf_counter() - t0) * 1000.0

        detections = []
        for r in results:
            for box in r.boxes:
                coords = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                cls_id = int(box.cls[0])
                cname = UNIFIED_CLASSES[cls_id] if cls_id < len(UNIFIED_CLASSES) else f"class_{cls_id}"

                detections.append({
                    "class_id": cls_id,
                    "class_name": cname,
                    "confidence": round(conf, 4),
                    "bbox_xyxy": [round(c, 1) for c in coords],
                })

        return detections, latency_ms

    def run_inference_onnx(self, img_path: Path, conf_threshold: float = 0.25, iou_threshold: float = 0.45) -> Tuple[List[Dict[str, Any]], float]:
        """Runs native ONNXRuntime inference with NMS."""
        import cv2
        import numpy as np
        import onnxruntime as ort

        session = ort.InferenceSession(str(self.model_path), providers=["CPUExecutionProvider"])
        input_name = session.get_inputs()[0].name

        # Preprocess
        img_bgr = cv2.imread(str(img_path))
        orig_h, orig_w = img_bgr.shape[:2]
        img_resized = cv2.resize(img_bgr, (640, 640))
        img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
        input_data = np.transpose(img_rgb, (2, 0, 1)).astype(np.float32) / 255.0
        input_data = np.expand_dims(input_data, axis=0)

        # Infer
        t0 = time.perf_counter()
        outputs = session.run(None, {input_name: input_data})
        latency_ms = (time.perf_counter() - t0) * 1000.0

        # Postprocess YOLOv8 output: shape [1, 10, 8400]
        preds = outputs[0][0]  # [10, 8400]
        if preds.shape[0] != 10 and preds.shape[1] == 10:
            preds = preds.T

        boxes = []
        scores = []
        class_ids = []

        num_proposals = preds.shape[1]
        for i in range(num_proposals):
            cx, cy, w, h = preds[0, i], preds[1, i], preds[2, i], preds[3, i]
            class_scores = preds[4:, i]
            max_cid = int(np.argmax(class_scores))
            max_score = float(class_scores[max_cid])

            if max_score >= conf_threshold:
                x1 = (cx - w / 2) * (orig_w / 640.0)
                y1 = (cy - h / 2) * (orig_h / 640.0)
                bw = w * (orig_w / 640.0)
                bh = h * (orig_h / 640.0)

                boxes.append([int(x1), int(y1), int(bw), int(bh)])
                scores.append(max_score)
                class_ids.append(max_cid)

        # Apply NMS
        indices = cv2.dnn.NMSBoxes(boxes, scores, conf_threshold, iou_threshold)
        detections = []
        if len(indices) > 0:
            for idx in indices.flatten():
                bx, by, bw, bh = boxes[idx]
                cid = class_ids[idx]
                cname = UNIFIED_CLASSES[cid] if cid < len(UNIFIED_CLASSES) else f"class_{cid}"
                detections.append({
                    "class_id": cid,
                    "class_name": cname,
                    "confidence": round(scores[idx], 4),
                    "bbox_xyxy": [bx, by, bx + bw, by + bh],
                })

        return detections, latency_ms

    def verify(self, test_image_path: str | Path | None = None, conf_threshold: float = 0.20) -> Dict[str, Any]:
        """
        Executes end-to-end verification and prints detection telemetry.
        """
        if test_image_path is None or not Path(test_image_path).exists():
            img_path = self.generate_test_image()
        else:
            img_path = Path(test_image_path).resolve()

        print(f"\n[*] Executing Edge Vision Verification...")
        print(f"    Engine: {self.format.upper()} | Model: {self.model_path.name}")
        print(f"    Test Image: {img_path}")

        if self.format == ".onnx":
            detections, latency_ms = self.run_inference_onnx(img_path, conf_threshold=conf_threshold)
        else:
            detections, latency_ms = self.run_inference_pytorch(img_path, conf_threshold=conf_threshold)

        # Draw overlay
        self.draw_detection_overlay(img_path, detections)

        # Print structured telemetry table
        print("\n" + "=" * 76)
        print("  WORKPLACE SAFETY & HAZARD INFERENCE TELEMETRY REPORT")
        print("=" * 76)
        print(f" Model Engine:      {self.model_path.name} ({self.format})")
        print(f" Inference Latency: {latency_ms:.2f} ms ({1000.0/max(latency_ms, 0.1):.1f} FPS)")
        print(f" Total Detections:  {len(detections)}")
        print("-" * 76)
        print(f" {'#':<3} | {'Class ID':<8} | {'Class Name':<18} | {'Confidence':<12} | {'Bounding Box (XYXY)':<24}")
        print("-" * 76)

        for i, d in enumerate(detections, 1):
            print(f" {i:<3} | {d['class_id']:<8} | {d['class_name']:<18} | {d['confidence']*100:.1f}%{'':<6} | {str(d['bbox_xyxy']):<24}")

        print("-" * 76)

        # Compliance Breakdown
        ppe_detected = [d["class_name"] for d in detections if d["class_id"] in [0, 1, 2, 3]]
        hazards_detected = [d["class_name"] for d in detections if d["class_id"] in [4, 5]]

        print(f" Safety Compliance Gear Detected: {list(set(ppe_detected)) or 'None'}")
        print(f" Active Environmental Hazards:   {list(set(hazards_detected)) or 'All Clear'}")
        print("=" * 76 + "\n")

        return {
            "model": str(self.model_path),
            "latency_ms": latency_ms,
            "detections": detections,
            "ppe_gear": list(set(ppe_detected)),
            "hazards": list(set(hazards_detected)),
        }

    def draw_detection_overlay(self, img_path: Path, detections: List[Dict[str, Any]]) -> Path:
        """Draws bounding boxes and labels on the image and saves the overlay."""
        from PIL import Image, ImageDraw

        img = Image.open(img_path).convert("RGB")
        draw = ImageDraw.Draw(img)

        for d in detections:
            cname = d["class_name"]
            conf = d["confidence"]
            box = d["bbox_xyxy"]
            color = CLASS_COLORS.get(cname, (0, 255, 0))

            # Bounding box
            draw.rectangle(box, outline=color, width=3)

            # Label banner
            label_txt = f"{cname} {int(conf*100)}%"
            draw.rectangle([box[0], max(0, box[1] - 18), box[0] + len(label_txt) * 9, box[1]], fill=color)
            draw.text((box[0] + 3, max(0, box[1] - 16)), label_txt, fill=(0, 0, 0))

        out_annotated = img_path.parent / "detection_result.jpg"
        img.save(out_annotated, "JPEG", quality=95)
        print(f"[✓] Annotated detection overlay saved -> {out_annotated}")
        return out_annotated


def main():
    parser = argparse.ArgumentParser(description="Verify 6-Class Safety YOLO Pipeline")
    parser.add_argument("--model", type=str, default="./runs/train/safety_yolo/weights/best.onnx", help="Path to .pt or .onnx model")
    parser.add_argument("--image", type=str, default=None, help="Path to test image (default: synthetic test)")
    parser.add_argument("--conf", type=float, default=0.20, help="Confidence threshold")
    args = parser.parse_args()

    verifier = SafetyPipelineVerifier(model_path=args.model)
    verifier.verify(test_image_path=args.image, conf_threshold=args.conf)


if __name__ == "__main__":
    main()
