"""Vision module for YOLO training, quantization, and edge export."""
from .train_yolo import YoloEmergencyTrainer
from .export_yolo import YoloEdgeExporter

UNIFIED_SAFETY_CLASSES = [
    "face",
    "safety_goggles",
    "safety_suit",
    "helmet",
    "fire",
    "smoke",
]

__all__ = ["YoloEmergencyTrainer", "YoloEdgeExporter", "UNIFIED_SAFETY_CLASSES"]
