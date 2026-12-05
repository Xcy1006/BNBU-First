"""Evaluate a trained detector on the held-out seven-class split."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

from model.training_code.paths import DATA_YAML, EVALUATION_RUNS, configure_storage


def evaluate_detector(weights, data, output, device, batch=16):
    output = output.resolve()
    if output.exists():
        raise FileExistsError(output)
    configure_storage()
    from ultralytics import YOLO

    with weights.open("rb") as handle:
        weights_sha256 = file_digest(handle, "sha256").hexdigest()
    results = YOLO(str(weights)).val(
        data=str(data.resolve()), split="test", imgsz=512, batch=batch, workers=0,
        device=device, conf=0.001, iou=0.7, project=str(output.parent),
        name=output.name, exist_ok=False, plots=True,
    )
    record = {
        "weights": weights.as_posix(),
        "weights_sha256": weights_sha256,
        "dataset": data.as_posix(),
        "split": "test",
        "aggregate": results.results_dict,
        "per_class": results.summary(decimals=8),
    }
    metrics_path = output / "metrics.json"
    metrics_path.write_text(json.dumps(record, indent=2, default=float) + "\n", encoding="utf-8")
    print(f"Metrics written to {metrics_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=DATA_YAML)
    parser.add_argument("--output", type=Path, default=EVALUATION_RUNS / "test")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--batch", type=int, default=16)
    args = parser.parse_args()
    evaluate_detector(args.weights, args.data, args.output, args.device, args.batch)


if __name__ == "__main__":
    main()
