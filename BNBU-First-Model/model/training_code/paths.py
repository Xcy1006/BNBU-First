"""Paths and dependency setup shared by training and detector evaluation."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAINING_DATA = ROOT / "training_dataset"
DATA_YAML = TRAINING_DATA / "data.yaml"
DETECTOR_RUNS = ROOT / "runs" / "detector"
EVALUATION_RUNS = ROOT / "runs" / "evaluation"


def configure_storage():
    for variable, folder in {
        "YOLO_CONFIG_DIR": ".config/ultralytics",
        "MPLCONFIGDIR": ".cache/matplotlib",
        "TORCH_HOME": ".cache/torch",
        "CUDA_CACHE_PATH": ".cache/nvidia",
    }.items():
        path = ROOT / folder
        path.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault(variable, str(path))
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")
