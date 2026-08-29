"""
YOLO Model Quantization & Mobile Export Pipeline for Android / Edge Nodes.

Exports fine-tuned PyTorch YOLO checkpoints (.pt) to:
1. TensorFlow Lite (.tflite) with FP16 and INT8 quantization for Android NNAPI/GPU.
2. ONNX (.onnx) runtime format with optimized graph topology.

Includes verification, latency benchmarking, and automated deployment into Hydra Android assets.
"""

from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path
from typing import Any

from utils.logger import get_logger

logger = get_logger(__name__)


class YoloEdgeExporter:
    """Handles multi-target export, quantization, edge latency benchmarking, and asset deployment."""

    def __init__(self, weights_path: str | Path = "yolov8n.pt"):
        self.weights_path = Path(weights_path).resolve()
        if not self.weights_path.exists():
            logger.warning("Weights file not found at {}. Using base yolov8n.pt download.", self.weights_path)
            self.weights_path = Path("yolov8n.pt")

    def export_tflite(
        self,
        imgsz: int = 640,
        int8_quantization: bool = False,
        half_precision: bool = False,
        deploy_to_hydra: bool = True,
    ) -> Path:
        """
        Exports model to TFLite format optimized for mobile deployment.
        """
        from ultralytics import YOLO

        logger.info(
            "Exporting {} to TFLite (imgsz={}, int8={}, half={})...",
            self.weights_path,
            imgsz,
            int8_quantization,
            half_precision,
        )

        model = YOLO(str(self.weights_path))
        exported_file = model.export(
            format="tflite",
            imgsz=imgsz,
            int8=int8_quantization,
            half=half_precision,
            nms=False,  # Use raw head output so YoloDetector receives [1, 7, 8400] or [1, 8400, 7]
        )

        exported_path = Path(exported_file).resolve()
        logger.success("TFLite model successfully exported to: {}", exported_path)

        if deploy_to_hydra:
            self.deploy_to_hydra_assets(exported_path)

        return exported_path

    def deploy_to_hydra_assets(self, tflite_path: str | Path) -> Path | None:
        """
        Copies the exported TFLite model directly into the Hydra Android app's assets folder.
        """
        source = Path(tflite_path)
        if not source.exists():
            # If tflite_path is a directory (saved_model format), find the .tflite inside
            if source.is_dir():
                tflite_candidates = list(source.glob("*.tflite"))
                if tflite_candidates:
                    source = tflite_candidates[0]
                else:
                    logger.error("No .tflite file found in directory {}", source)
                    return None
            else:
                logger.error("TFLite file does not exist at {}", source)
                return None

        # Resolve destination path to Hydra/app/src/main/assets/yolo_emergency.tflite
        backend_dir = Path(__file__).resolve().parent.parent
        project_root = backend_dir.parent
        hydra_assets_dir = project_root / "Hydra" / "app" / "src" / "main" / "assets"
        hydra_assets_dir.mkdir(parents=True, exist_ok=True)

        target_file = hydra_assets_dir / "yolo_emergency.tflite"
        shutil.copy2(source, target_file)
        logger.success(
            "Successfully deployed TFLite model to Hydra assets: {} ({:.2f} MB)",
            target_file,
            target_file.stat().st_size / (1024 * 1024),
        )
        return target_file

    def export_onnx(
        self,
        imgsz: int = 640,
        opset: int = 12,
        simplify: bool = True,
        half: bool = False,
    ) -> Path:
        """
        Exports model to ONNX format.
        """
        from ultralytics import YOLO

        logger.info("Exporting {} to ONNX (imgsz={}, opset={}, simplify={})...", self.weights_path, imgsz, opset, simplify)

        model = YOLO(str(self.weights_path))
        exported_file = model.export(
            format="onnx",
            imgsz=imgsz,
            opset=opset,
            simplify=simplify,
            half=half,
            dynamic=False,
        )

        exported_path = Path(exported_file).resolve()
        logger.success("ONNX model successfully exported to: {}", exported_path)
        return exported_path

    def benchmark_tflite(self, tflite_path: str | Path, runs: int = 20, imgsz: int = 640) -> dict[str, Any]:
        """
        Benchmarks inference latency of the exported TFLite model.
        """
        import numpy as np

        tflite_path = Path(tflite_path)
        if not tflite_path.exists():
            logger.error("TFLite file does not exist at {}", tflite_path)
            return {"error": "file_not_found"}

        try:
            import tensorflow as tf
            interpreter = tf.lite.Interpreter(model_path=str(tflite_path))
            interpreter.allocate_tensors()

            input_details = interpreter.get_input_details()
            output_details = interpreter.get_output_details()

            input_shape = input_details[0]["shape"]
            dummy_input = np.random.uniform(0.0, 1.0, size=input_shape).astype(np.float32)

            # Warmup
            for _ in range(3):
                interpreter.set_tensor(input_details[0]["index"], dummy_input)
                interpreter.invoke()

            latencies = []
            for _ in range(runs):
                t0 = time.perf_counter()
                interpreter.set_tensor(input_details[0]["index"], dummy_input)
                interpreter.invoke()
                latencies.append((time.perf_counter() - t0) * 1000)

            avg_ms = float(np.mean(latencies))
            p95_ms = float(np.percentile(latencies, 95))
            fps = 1000.0 / avg_ms if avg_ms > 0 else 0

            metrics = {
                "model_path": str(tflite_path),
                "file_size_mb": round(tflite_path.stat().st_size / (1024 * 1024), 2),
                "avg_latency_ms": round(avg_ms, 2),
                "p95_latency_ms": round(p95_ms, 2),
                "fps": round(fps, 1),
                "input_shape": list(input_shape),
                "output_shape": list(output_details[0]["shape"]),
            }

            logger.info("TFLite Edge Benchmark: {}", metrics)
            return metrics
        except Exception as exc:
            logger.warning("Local TFLite benchmark skipped/failed: {}. File size: {:.2f} MB", exc, tflite_path.stat().st_size / (1024 * 1024))
            return {"file_size_mb": round(tflite_path.stat().st_size / (1024 * 1024), 2)}


def main():
    parser = argparse.ArgumentParser(description="Export and quantize YOLO for edge and mobile deployment")
    parser.add_argument("--weights", type=str, default="yolov8n.pt", help="Path to PyTorch .pt weights")
    parser.add_argument("--format", type=str, choices=["tflite", "onnx", "all"], default="tflite", help="Target export format")
    parser.add_argument("--imgsz", type=int, default=640, help="Input dimension")
    parser.add_argument("--int8", action="store_true", help="Enable INT8 quantization")
    parser.add_argument("--deploy", action="store_true", default=True, help="Deploy .tflite to Hydra assets")
    parser.add_argument("--benchmark", action="store_true", help="Run latency benchmark after export")
    args = parser.parse_args()

    exporter = YoloEdgeExporter(weights_path=args.weights)

    if args.format in ["tflite", "all"]:
        tflite_file = exporter.export_tflite(imgsz=args.imgsz, int8_quantization=args.int8, deploy_to_hydra=args.deploy)
        if args.benchmark:
            exporter.benchmark_tflite(tflite_file, imgsz=args.imgsz)

    if args.format in ["onnx", "all"]:
        exporter.export_onnx(imgsz=args.imgsz)


if __name__ == "__main__":
    main()

