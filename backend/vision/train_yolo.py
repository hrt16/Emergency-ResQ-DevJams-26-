"""
YOLOv8 / YOLOv11 Multi-Class Fine-Tuning Pipeline for Mobile Edge Vision.

Target Classes:
  0: human (trapped victim)
  1: fire (active flame hazard)
  2: smoke (smoke accumulation)

This script manages dataset downloading/formatting from Roboflow Universe / D-Fire,
configures hyperparameters for edge model training, executes training via Ultralytics,
evaluates precision/recall/mAP metrics, and produces the optimized weights.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path
from typing import Any

from utils.logger import get_logger

logger = get_logger(__name__)

# Default dataset configuration YAML template
DATASET_YAML_TEMPLATE = """# VyapaarAI / EmergencyResQ Tri-Class Emergency Detection Dataset
path: {dataset_dir}
train: images/train
val: images/val
test: images/test

# Classes
names:
  0: human
  1: fire
  2: smoke
"""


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

    def download_roboflow_dataset(self, api_key: str | None = None, workspace: str = "emergency", project: str = "d-fire", version: int = 1) -> None:
        """
        Downloads annotated D-Fire / FLAME dataset from Roboflow Universe if API key is provided.
        Falls back to local dataset verification if already populated.
        """
        if not api_key:
            logger.info("No Roboflow API key provided. Using existing local dataset at {}", self.data_dir)
            return

        try:
            from roboflow import Roboflow
            rf = Roboflow(api_key=api_key)
            proj = rf.workspace(workspace).project(project)
            dataset = proj.version(version).download("yolov8", location=str(self.data_dir))
            logger.success("Dataset successfully downloaded from Roboflow: {}", dataset.location)
        except ImportError:
            logger.warning("roboflow package not installed. Run 'pip install roboflow' to auto-download.")
        except Exception as exc:
            logger.error("Failed to download from Roboflow: {}. Using local files.", exc)

    def train(
        self,
        epochs: int = 50,
        batch_size: int = 16,
        imgsz: int = 640,
        device: str = "auto",
        workers: int = 4,
        patience: int = 15,
    ) -> Path:
        """
        Executes YOLO fine-tuning.
        """
        try:
            from ultralytics import YOLO
        except ImportError:
            logger.error("Ultralytics not installed. Run 'pip install ultralytics'.")
            raise

        self.setup_dataset_structure()

        logger.info("Initializing YOLO model with base weights: {}", self.base_model)
        model = YOLO(self.base_model)

        logger.info(
            "Starting training for {} epochs (batch={}, imgsz={}, device={})",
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
            val=True,
            save=True,
            verbose=True,
        )

        best_weights = self.output_dir / "emergency_resq_yolo" / "weights" / "best.pt"
        logger.success("Training complete! Best weights saved to {}", best_weights)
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
            "map50": float(metrics.box.map50),
            "map50_95": float(metrics.box.map),
            "precision": float(metrics.box.mp),
            "recall": float(metrics.box.mr),
            "classes": {
                "human": float(metrics.box.maps[0]) if len(metrics.box.maps) > 0 else 0.0,
                "fire": float(metrics.box.maps[1]) if len(metrics.box.maps) > 1 else 0.0,
                "smoke": float(metrics.box.maps[2]) if len(metrics.box.maps) > 2 else 0.0,
            },
        }
        logger.info("Validation Results: {}", json.dumps(results_summary, indent=2))
        return results_summary


def main():
    parser = argparse.ArgumentParser(description="Fine-tune YOLO for Human, Fire, and Smoke detection")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Base YOLO model (yolov8n.pt or yolov11n.pt)")
    parser.add_argument("--epochs", type=int, default=50, help="Training epochs")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--imgsz", type=int, default=640, help="Input image resolution")
    parser.add_argument("--device", type=str, default="auto", help="Compute device (0, cpu, or auto)")
    parser.add_argument("--roboflow_key", type=str, default=None, help="Roboflow API key for D-Fire dataset")
    args = parser.parse_args()

    trainer = YoloEmergencyTrainer(base_model=args.model)
    trainer.download_roboflow_dataset(api_key=args.roboflow_key)
    trainer.train(epochs=args.epochs, batch_size=args.batch, imgsz=args.imgsz, device=args.device)
    trainer.evaluate()


if __name__ == "__main__":
    main()
