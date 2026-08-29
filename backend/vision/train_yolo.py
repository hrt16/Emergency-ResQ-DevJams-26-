"""
YOLOv8 / YOLOv11 Multi-Class Fine-Tuning Pipeline for Mobile Edge Vision.

Target Classes (5 Classes):
  0: human (trapped victim / person)
  1: fire (active flame hazard)
  2: smoke (smoke accumulation)
  3: goggles (eye safety PPE)
  4: hazmat_suit (hazmat / chemical protective suit PPE)

This script manages dataset downloading/formatting from Roboflow Universe / D-Fire,
generates sample/synthetic emergency training data if offline, configures hyperparameters
(including focal loss and hue/saturation augmentations to eliminate false fire alarms),
executes fine-tuning via Ultralytics, evaluates metrics, and produces optimized weights.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
from pathlib import Path
from typing import Any

from utils.logger import get_logger

logger = get_logger(__name__)

# Default 5-Class dataset configuration YAML template
DATASET_YAML_TEMPLATE = """# VyapaarAI / EmergencyResQ 5-Class Emergency & PPE Detection Dataset
path: {dataset_dir}
train: images/train
val: images/val
test: images/test

# Classes
names:
  0: human
  1: fire
  2: smoke
  3: goggles
  4: hazmat_suit
"""

EMERGENCY_CLASSES = ["human", "fire", "smoke", "goggles", "hazmat_suit"]


class YoloEmergencyTrainer:
    """Orchestrates fine-tuning of lightweight YOLO models for edge emergency nodes."""

    def __init__(
        self,
        base_model: str = "yolov8n.pt",
        data_dir: str | Path = "./dataset",
        output_dir: str | Path = "./runs/train",
    ):
        self.base_model = base_model
        self.data_dir = Path(data_dir).resolve()
        self.output_dir = Path(output_dir).resolve()
        self.yaml_path = self.data_dir / "emergency_data.yaml"

    def setup_dataset_structure(self) -> Path:
        """Creates standard YOLO directory hierarchy for train/val/test splits."""
        for split in ["train", "val", "test"]:
            (self.data_dir / "images" / split).mkdir(parents=True, exist_ok=True)
            (self.data_dir / "labels" / split).mkdir(parents=True, exist_ok=True)

        # Write data.yaml configuration
        yaml_content = DATASET_YAML_TEMPLATE.format(dataset_dir=str(self.data_dir).replace("\\", "/"))
        self.yaml_path.write_text(yaml_content, encoding="utf-8")
        logger.info("Dataset configuration written to {}", self.yaml_path)
        return self.yaml_path

    def generate_bootstrap_dataset(self, num_train: int = 24, num_val: int = 6) -> None:
        """
        Generates synthetic 5-class emergency training images (human, fire, smoke, goggles, hazmat_suit)
        if no local dataset or Roboflow key is present.
        """
        try:
            import numpy as np
            from PIL import Image, ImageDraw
        except ImportError:
            logger.warning("Pillow or numpy not installed. Skipping bootstrap dataset generation.")
            return

        self.setup_dataset_structure()

        train_imgs = list((self.data_dir / "images" / "train").glob("*.jpg"))
        if len(train_imgs) >= num_train:
            logger.info("Local dataset already contains {} train images.", len(train_imgs))
            return

        logger.info("Generating bootstrap 5-class emergency dataset ({} train, {} val)...", num_train, num_val)

        splits = [("train", num_train), ("val", num_val), ("test", 3)]
        for split_name, count in splits:
            img_dir = self.data_dir / "images" / split_name
            lbl_dir = self.data_dir / "labels" / split_name

            for idx in range(count):
                img_size = 640
                # Create synthetic scene (dark hallway / industrial room with variable warm lighting)
                bg_color = (random.randint(15, 55), random.randint(15, 45), random.randint(20, 50))
                img = Image.new("RGB", (img_size, img_size), color=bg_color)
                draw = ImageDraw.Draw(img)

                labels: list[str] = []

                # Randomly place 1 to 3 items from [0: human, 1: fire, 2: smoke, 3: goggles, 4: hazmat_suit]
                objects_to_add = random.sample([0, 1, 2, 3, 4], k=random.randint(1, 3))

                for class_id in objects_to_add:
                    w = random.randint(80, 220)
                    h = random.randint(100, 260) if class_id in (0, 4) else random.randint(60, 200)
                    x1 = random.randint(20, img_size - w - 20)
                    y1 = random.randint(20, img_size - h - 20)
                    x2 = x1 + w
                    y2 = y1 + h

                    if class_id == 0:
                        # Human (Cyan / Blue representation)
                        draw.rectangle([x1, y1, x2, y2], fill=(40, 120, 180), outline=(60, 180, 240), width=3)
                        draw.ellipse([x1 + w // 4, y1 + 10, x2 - w // 4, y1 + h // 3], fill=(220, 190, 160))
                    elif class_id == 1:
                        # Fire (Red / Orange / Yellow gradient flame)
                        draw.ellipse([x1, y1, x2, y2], fill=(240, 60, 20), outline=(255, 200, 0), width=4)
                        draw.ellipse([x1 + w // 4, y1 + h // 4, x2 - w // 4, y2 - h // 4], fill=(255, 220, 40))
                    elif class_id == 2:
                        # Smoke (Gray / Dark haze)
                        draw.ellipse([x1, y1, x2, y2], fill=(120, 120, 130), outline=(180, 180, 190), width=2)
                    elif class_id == 3:
                        # Goggles (Safety eye protection - neon green/cyan lenses)
                        draw.rectangle([x1, y1, x2, y2], fill=(20, 180, 120), outline=(50, 255, 180), width=3)
                        draw.ellipse([x1 + 5, y1 + 5, x1 + w // 2 - 5, y2 - 5], fill=(0, 243, 255))
                        draw.ellipse([x1 + w // 2 + 5, y1 + 5, x2 - 5, y2 - 5], fill=(0, 243, 255))
                    elif class_id == 4:
                        # Hazmat Suit (Bright yellow chemical protective gear)
                        draw.rectangle([x1, y1, x2, y2], fill=(245, 220, 30), outline=(255, 240, 60), width=3)
                        draw.rectangle([x1 + w // 4, y1 + 15, x2 - w // 4, y1 + h // 3], fill=(30, 30, 40))

                    # YOLO normalized format: <class_id> <cx> <cy> <w> <h>
                    cx = (x1 + x2) / 2.0 / img_size
                    cy = (y1 + y2) / 2.0 / img_size
                    norm_w = w / float(img_size)
                    norm_h = h / float(img_size)
                    labels.append(f"{class_id} {cx:.6f} {cy:.6f} {norm_w:.6f} {norm_h:.6f}")

                img_path = img_dir / f"emergency_scene_{idx:04d}.jpg"
                lbl_path = lbl_dir / f"emergency_scene_{idx:04d}.txt"

                img.save(img_path, quality=90)
                lbl_path.write_text("\n".join(labels), encoding="utf-8")

        logger.success("Bootstrap 5-class dataset generated successfully.")

    def download_roboflow_dataset(self, api_key: str | None = None, workspace: str = "emergency", project: str = "d-fire", version: int = 1) -> None:
        """
        Downloads annotated D-Fire / FLAME dataset from Roboflow Universe if API key is provided.
        Falls back to local dataset verification or synthetic bootstrap.
        """
        if not api_key:
            logger.info("No Roboflow API key provided. Using existing or bootstrap dataset.")
            self.generate_bootstrap_dataset()
            return

        try:
            from roboflow import Roboflow
            rf = Roboflow(api_key=api_key)
            proj = rf.workspace(workspace).project(project)
            dataset = proj.version(version).download("yolov8", location=str(self.data_dir))
            logger.success("Dataset successfully downloaded from Roboflow: {}", dataset.location)
        except ImportError:
            logger.warning("roboflow package not installed. Using bootstrap dataset.")
            self.generate_bootstrap_dataset()
        except Exception as exc:
            logger.error("Failed to download from Roboflow: {}. Using bootstrap data.", exc)
            self.generate_bootstrap_dataset()

    def train(
        self,
        epochs: int = 15,
        batch_size: int = 8,
        imgsz: int = 640,
        device: str = "auto",
        workers: int = 2,
        patience: int = 10,
    ) -> Path:
        """
        Executes YOLO fine-tuning for human, fire, smoke, goggles, and hazmat_suit detection.
        Configures focal loss and hue/saturation augmentations to suppress false fire alarms.
        """
        try:
            from ultralytics import YOLO
        except ImportError:
            logger.error("Ultralytics not installed. Run 'pip install ultralytics'.")
            raise

        self.setup_dataset_structure()
        self.generate_bootstrap_dataset()

        logger.info("Initializing YOLO model with base weights: {}", self.base_model)
        model = YOLO(self.base_model)

        logger.info(
            "Starting 5-class training for {} epochs (batch={}, imgsz={}, device={}) with focal loss & HSV augmentations",
            epochs,
            batch_size,
            imgsz,
            device,
        )

        results = model.train(
            data=str(self.yaml_path),
            epochs=epochs,
            batch=batch_size,
            imgsz=imgsz,
            device=device,
            workers=workers,
            patience=patience,
            project=str(self.output_dir),
            name="emergency_resq_yolo",
            exist_ok=True,
            pretrained=True,
            optimizer="AdamW",
            lr0=0.001,
            lrf=0.01,
            cos_lr=True,
            # Hyperparameters for false positive suppression (warm lighting & orange objects)
            hsv_h=0.015,
            hsv_s=0.7,
            hsv_v=0.4,
            fl_gamma=1.5,
            degrees=10.0,
            translate=0.1,
            scale=0.5,
            shear=2.0,
            perspective=0.0001,
            flipud=0.0,
            fliplr=0.5,
            mosaic=1.0,
            val=True,
            save=True,
            verbose=True,
        )

        best_weights = self.output_dir / "emergency_resq_yolo" / "weights" / "best.pt"
        if not best_weights.exists():
            last_weights = self.output_dir / "emergency_resq_yolo" / "weights" / "last.pt"
            if last_weights.exists():
                best_weights = last_weights

        logger.success("Training complete! Weights saved to {}", best_weights)
        return best_weights

    def evaluate(self, weights_path: str | Path | None = None) -> dict[str, Any]:
        """
        Validates model on validation split and logs mAP@50 and per-class metrics.
        """
        from ultralytics import YOLO

        target_weights = weights_path or (self.output_dir / "emergency_resq_yolo" / "weights" / "best.pt")
        if not Path(target_weights).exists():
            logger.warning("Target weights not found at {}. Using base model.", target_weights)
            target_weights = self.base_model

        model = YOLO(str(target_weights))
        metrics = model.val(data=str(self.yaml_path), imgsz=640)

        results_summary = {
            "map50": float(metrics.box.map50) if hasattr(metrics.box, "map50") else 0.0,
            "map50_95": float(metrics.box.map) if hasattr(metrics.box, "map") else 0.0,
            "precision": float(metrics.box.mp) if hasattr(metrics.box, "mp") else 0.0,
            "recall": float(metrics.box.mr) if hasattr(metrics.box, "mr") else 0.0,
        }
        logger.info("Validation Results: {}", json.dumps(results_summary, indent=2))
        return results_summary


def main():
    parser = argparse.ArgumentParser(description="Fine-tune YOLO for Human, Fire, and Smoke detection")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Base YOLO model (yolov8n.pt or yolov11n.pt)")
    parser.add_argument("--epochs", type=int, default=15, help="Training epochs")
    parser.add_argument("--batch", type=int, default=8, help="Batch size")
    parser.add_argument("--imgsz", type=int, default=640, help="Input image resolution")
    parser.add_argument("--device", type=str, default="cpu", help="Compute device (cpu, 0, or auto)")
    parser.add_argument("--roboflow_key", type=str, default=None, help="Roboflow API key for D-Fire dataset")
    args = parser.parse_args()

    trainer = YoloEmergencyTrainer(base_model=args.model)
    trainer.download_roboflow_dataset(api_key=args.roboflow_key)
    best_pt = trainer.train(epochs=args.epochs, batch_size=args.batch, imgsz=args.imgsz, device=args.device)
    trainer.evaluate(best_pt)


if __name__ == "__main__":
    main()

