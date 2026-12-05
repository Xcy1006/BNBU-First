"""Train one of the final seven-class detector variants."""

import argparse
from hashlib import file_digest
from pathlib import Path

from model.evaluation_code.detector import evaluate_detector
from model.training_code.paths import DATA_YAML, DETECTOR_RUNS, EVALUATION_RUNS, ROOT, configure_storage

VARIANT = "yolov8s"
PRETRAINED_SHA256 = "268e5bb54c640c96c3510224833bc2eeacab4135c6deb41502156e39986b562d"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA_YAML)
    parser.add_argument("--batch", type=int, default=16)
    args = parser.parse_args()
    data = args.data.resolve()
    if not data.is_file():
        raise FileNotFoundError(f"Extract the project data first. Missing: {data}")
    run = DETECTOR_RUNS / VARIANT
    test_output = EVALUATION_RUNS / VARIANT
    for path in (run, test_output):
        if path.exists():
            raise FileExistsError(f"An existing run uses this path: {path}")
    weights = ROOT / "checkpoints" / "pretrained" / f"{VARIANT}.pt"
    with weights.open("rb") as handle:
        if file_digest(handle, "sha256").hexdigest() != PRETRAINED_SHA256:
            raise ValueError(f"Unexpected pretrained checkpoint: {weights}")

    configure_storage()
    import torch
    from ultralytics import YOLO

    if not torch.cuda.is_available():
        raise RuntimeError("The final training configuration requires a CUDA GPU.")
    YOLO(str(weights)).train(
        data=str(data), project=str(run.parent), name=run.name,
        epochs=100, patience=12, save_period=10, imgsz=512, batch=args.batch,
        optimizer="AdamW", lr0=0.001, lrf=0.01, cos_lr=True,
        warmup_epochs=3.0, close_mosaic=5, seed=42, deterministic=True,
        device=0, workers=0, amp=True, cache=False, val=True, exist_ok=False,
    )
    torch.cuda.empty_cache()
    evaluate_detector(run / "weights" / "best.pt", data, test_output, "0", args.batch)


if __name__ == "__main__":
    main()
