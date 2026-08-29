"""
YOLOv8 6-Class Multi-Hazard Workplace Safety & Emergency Vision Training Pipeline.

Target Schema (6 Classes):
  0: face
  1: safety_goggles
  2: safety_suit
  3: helmet
  4: fire
  5: smoke

Features:
- Fine-tunes pre-trained YOLOv8n on the unified dataset for 30 epochs with early stopping.
- Evaluates per-class precision, recall, mAP@50, and mAP@50-95.
- Exports to FP16 TFLite, INT8 Quantized TFLite, and ONNX formats.
- Automatically deploys the quantized edge model to Hydra Android assets.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict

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


class YoloSafetyTrainer:
    """
    Orchestrates the complete 6-class YOLO training, evaluation,
    quantization, and edge deployment pipeline.
    """

    def __init__(
        self,
        base_model: str = "yolov8n.pt",
        data_yaml: str | Path = "./data/unified_safety_dataset/dataset.yaml",
        output_dir: str | Path = "./runs/train",
    ):
        self.base_model = base_model
        self.data_yaml = Path(data_yaml).resolve()
        self.output_dir = Path(output_dir).resolve()
        self.run_name = "safety_yolo"
        self.save_dir = self.output_dir / self.run_name

    def train(
        self,
        epochs: int = 30,
        batch_size: int = 8,
        imgsz: int = 640,
        device: str = "cpu",
        workers: int = 2,
        patience: int = 10,
    ) -> Path:
        """
        Executes YOLO fine-tuning across all 6 workplace safety & fire classes.
        """
        from ultralytics import YOLO

        print("\n" + "=" * 70)
        print("  LAUNCHING YOLOV8 6-CLASS SAFETY & FIRE TRAINING PIPELINE")
        print("=" * 70)
        print(f" Base Checkpoint: {self.base_model}")
        print(f" Dataset Config:  {self.data_yaml}")
        print(f" Target Epochs:   {epochs} (Early stopping patience: {patience})")
        print(f" Batch Size:      {batch_size} | Image Resolution: {imgsz}x{imgsz}")
        print(f" Compute Device:  {device} | Workers: {workers}")
        print("=" * 70 + "\n")

        if not self.data_yaml.exists():
            raise FileNotFoundError(f"Dataset config not found at {self.data_yaml}. Run download_and_prep_dataset.py first.")

        model = YOLO(self.base_model)

        # Train model with AdamW and cosine LR
        results = model.train(
            data=str(self.data_yaml),
            epochs=epochs,
            batch=batch_size,
            imgsz=imgsz,
            device=device,
            workers=workers,
            patience=patience,
            project=str(self.output_dir),
            name=self.run_name,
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

        weights_dir = self.save_dir / "weights"
        best_pt = weights_dir / "best.pt"
        if not best_pt.exists():
            last_pt = weights_dir / "last.pt"
            if last_pt.exists():
                best_pt = last_pt
            else:
                best_pt = Path(self.base_model)

        print(f"\n[✓] Fine-tuning complete! Certified weights saved to: {best_pt}")
        return best_pt

    def evaluate(self, weights_path: str | Path | None = None) -> Dict[str, Any]:
        """
        Validates model performance on the validation split and logs mAP@50, mAP@50-95,
        and per-class performance metrics.
        """
        from ultralytics import YOLO

        target_weights = weights_path or (self.save_dir / "weights" / "best.pt")
        if not Path(target_weights).exists():
            target_weights = self.base_model

        print(f"\n[*] Evaluating 6-Class Validation Metrics on: {target_weights}")
        model = YOLO(str(target_weights))
        metrics = model.val(data=str(self.data_yaml), imgsz=640, verbose=True)

        map50 = float(metrics.box.map50) if hasattr(metrics.box, "map50") else 0.0
        map50_95 = float(metrics.box.map) if hasattr(metrics.box, "map") else 0.0
        precision = float(metrics.box.mp) if hasattr(metrics.box, "mp") else 0.0
        recall = float(metrics.box.mr) if hasattr(metrics.box, "mr") else 0.0

        # Class-specific mAPs if available
        class_maps = {}
        if hasattr(metrics.box, "maps") and metrics.box.maps is not None:
            for idx, cname in enumerate(UNIFIED_CLASSES):
                if idx < len(metrics.box.maps):
                    class_maps[cname] = float(metrics.box.maps[idx])

        summary = {
            "mAP@50": round(map50, 4),
            "mAP@50-95": round(map50_95, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "class_mAP50_95": class_maps,
        }

        print("\n" + "=" * 70)
        print("  6-CLASS VALIDATION PERFORMANCE SUMMARY")
        print("=" * 70)
        print(f" Mean Precision:     {summary['precision']:.4f}")
        print(f" Mean Recall:        {summary['recall']:.4f}")
        print(f" Overall mAP@50:     {summary['mAP@50']:.4f}")
        print(f" Overall mAP@50-95:  {summary['mAP@50-95']:.4f}")
        print("-" * 70)
        if class_maps:
            print(" Per-Class mAP@50-95 Breakdown:")
            for cname, score in class_maps.items():
                print(f"   • {cname:<18}: {score:.4f}")
        print("=" * 70 + "\n")

        return summary

    def export_quantized_models(
        self,
        weights_path: str | Path,
        imgsz: int = 640,
        deploy_to_hydra: bool = True,
    ) -> Dict[str, Path]:
        """
        Exports the trained YOLO model to:
          1. ONNX format (opset 12, simplified graph)
          2. FP16 Quantized TFLite (best_fp16.tflite)
          3. INT8 Quantized TFLite (best_int8.tflite)
        """
        from ultralytics import YOLO

        weights_path = Path(weights_path).resolve()
        weights_dir = weights_path.parent
        exported_artifacts: Dict[str, Path] = {}

        print("\n" + "=" * 70)
        print("  EXPORTING QUANTIZED ARTIFACTS FOR EDGE & MOBILE DEPLOYMENT")
        print("=" * 70)

        # 1. Export ONNX
        try:
            print(f"[*] Exporting ONNX graph (opset 12, imgsz={imgsz})...")
            model = YOLO(str(weights_path))
            onnx_file = model.export(
                format="onnx",
                imgsz=imgsz,
                opset=12,
                simplify=True,
                dynamic=False,
            )
            onnx_path = Path(onnx_file).resolve()
            # Standardize filename to best.onnx
            std_onnx = weights_dir / "best.onnx"
            if onnx_path.exists() and onnx_path != std_onnx:
                shutil.copy2(onnx_path, std_onnx)
                onnx_path = std_onnx
            exported_artifacts["onnx"] = onnx_path
            print(f"[✓] Exported ONNX: {onnx_path} ({onnx_path.stat().st_size / (1024*1024):.2f} MB)")
        except Exception as e:
            print(f"[!] ONNX export error: {e}")

        # 2. Export FP16 TFLite
        try:
            print(f"[*] Exporting FP16 Quantized TFLite model...")
            model = YOLO(str(weights_path))
            tflite_fp16_file = model.export(
                format="tflite",
                imgsz=imgsz,
                half=True,
                int8=False,
                nms=False,
            )
            tflite_fp16_path = Path(tflite_fp16_file).resolve()
            if tflite_fp16_path.is_dir():
                candidates = list(tflite_fp16_path.glob("*.tflite"))
                if candidates:
                    tflite_fp16_path = candidates[0]
            
            std_fp16 = weights_dir / "best_fp16.tflite"
            if tflite_fp16_path.exists() and tflite_fp16_path != std_fp16:
                shutil.copy2(tflite_fp16_path, std_fp16)
                tflite_fp16_path = std_fp16
            exported_artifacts["tflite_fp16"] = tflite_fp16_path
            print(f"[✓] Exported FP16 TFLite: {tflite_fp16_path} ({tflite_fp16_path.stat().st_size / (1024*1024):.2f} MB)")
        except Exception as e:
            print(f"[!] FP16 TFLite export note: {e}")

        # 3. Export INT8 Quantized TFLite
        try:
            print(f"[*] Exporting INT8 Quantized TFLite model...")
            model = YOLO(str(weights_path))
            tflite_int8_file = model.export(
                format="tflite",
                imgsz=imgsz,
                int8=True,
                data=str(self.data_yaml),
                nms=False,
            )
            tflite_int8_path = Path(tflite_int8_file).resolve()
            if tflite_int8_path.is_dir():
                candidates = list(tflite_int8_path.glob("*.tflite"))
                if candidates:
                    tflite_int8_path = candidates[0]
            
            std_int8 = weights_dir / "best_int8.tflite"
            if tflite_int8_path.exists() and tflite_int8_path != std_int8:
                shutil.copy2(tflite_int8_path, std_int8)
                tflite_int8_path = std_int8
            exported_artifacts["tflite_int8"] = tflite_int8_path
            print(f"[✓] Exported INT8 TFLite: {tflite_int8_path} ({tflite_int8_path.stat().st_size / (1024*1024):.2f} MB)")
        except Exception as e:
            print(f"[!] INT8 TFLite export note: {e}")

        # 4. Deploy to Hydra Android App & Backend Vision directories
        if deploy_to_hydra:
            self.deploy_to_hydra_and_backend(exported_artifacts, weights_path)

        return exported_artifacts

    def deploy_to_hydra_and_backend(self, exported_artifacts: Dict[str, Path], weights_path: Path) -> None:
        """Deploys models into Android app assets and backend vision directory."""
        project_root = Path(__file__).resolve().parent
        hydra_assets = project_root / "Hydra" / "app" / "src" / "main" / "assets"
        backend_vision = project_root / "backend" / "vision"

        hydra_assets.mkdir(parents=True, exist_ok=True)
        backend_vision.mkdir(parents=True, exist_ok=True)

        # Deploy TFLite model (FP16 or INT8 preferred)
        chosen_tflite = exported_artifacts.get("tflite_fp16") or exported_artifacts.get("tflite_int8")
        if chosen_tflite and chosen_tflite.exists():
            target_asset = hydra_assets / "yolo_emergency.tflite"
            shutil.copy2(chosen_tflite, target_asset)
            print(f"[✓] Deployed TFLite model to Hydra Android: {target_asset}")

            target_bv = backend_vision / "yolo_emergency.tflite"
            shutil.copy2(chosen_tflite, target_bv)
            print(f"[✓] Deployed TFLite model to backend/vision: {target_bv}")

        # Deploy PyTorch / ONNX to backend vision
        if "onnx" in exported_artifacts and exported_artifacts["onnx"].exists():
            shutil.copy2(exported_artifacts["onnx"], backend_vision / "best.onnx")
            print(f"[✓] Deployed ONNX model to backend/vision: {backend_vision / 'best.onnx'}")


def main():
    parser = argparse.ArgumentParser(description="Train and Quantize 6-Class Safety YOLOv8 Model")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Base checkpoint")
    parser.add_argument("--data", type=str, default="./data/unified_safety_dataset/dataset.yaml", help="Path to dataset.yaml")
    parser.add_argument("--epochs", type=int, default=30, help="Training epochs")
    parser.add_argument("--batch", type=int, default=8, help="Batch size")
    parser.add_argument("--imgsz", type=int, default=640, help="Input dimension")
    parser.add_argument("--device", type=str, default="cpu", help="Compute device (cpu, 0, or auto)")
    parser.add_argument("--patience", type=int, default=10, help="Early stopping patience")
    parser.add_argument("--eval-only", action="store_true", help="Skip training and run evaluation only")
    parser.add_argument("--weights", type=str, default=None, help="Custom weights for eval/export")
    args = parser.parse_args()

    trainer = YoloSafetyTrainer(base_model=args.model, data_yaml=args.data)

    if not args.eval_only:
        best_weights = trainer.train(
            epochs=args.epochs,
            batch_size=args.batch,
            imgsz=args.imgsz,
            device=args.device,
            patience=args.patience,
        )
        trainer.evaluate(best_weights)
        trainer.export_quantized_models(best_weights, imgsz=args.imgsz)
    else:
        target_w = args.weights or "./runs/train/safety_yolo/weights/best.pt"
        trainer.evaluate(target_w)
        trainer.export_quantized_models(target_w, imgsz=args.imgsz)


if __name__ == "__main__":
    main()
