"""\u7528\u5e26\u4f4d\u7f6e\u6807\u6ce8\u7684\u516c\u5f00\u5b9e\u62cd\u7167\u7247\u9a8c\u8bc1\u8033\u673a\u76d2\u68c0\u6d4b。"""

from __future__ import annotations

import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageOps

from model.training_code.paths import EVALUATION_RUNS, ROOT, configure_storage

CASE_NAME = 'earbud_case'


DEFAULT_MANIFEST = ROOT / "evaluation_data" / "earbud_case_online_validation" / "manifest.json"
DEFAULT_OUTPUT = EVALUATION_RUNS / "public_cases"
CASE_ID = 6
MATCH_IOU = 0.5
BATCH_SIZE = 12


def read_samples(manifest: Path, content: bytes):
    document = json.loads(content.decode("utf-8-sig"))
    rows = document["photos"]
    if not rows:
        raise ValueError(f"\u6e05\u5355\u6ca1\u6709\u7167\u7247：{manifest}")

    identifiers, digests = set(), set()
    samples = []
    for row in rows:
        photo_id = row["id"]
        relative = Path(row["file"])
        path = (manifest.parent / relative).resolve()
        if relative.is_absolute() or not path.is_relative_to(manifest.parent):
            raise ValueError(f"{photo_id} \u7684\u6587\u4ef6\u5e94\u4f4d\u4e8e\u6e05\u5355\u76ee\u5f55\u5185：{relative}")
        content = path.read_bytes()
        digest = sha256(content).hexdigest()
        if photo_id in identifiers or digest in digests:
            raise ValueError(f"\u7167\u7247 ID \u6216\u6587\u4ef6\u5185\u5bb9\u91cd\u590d：{photo_id}")
        if row.get("sha256") and digest != row["sha256"].lower():
            raise ValueError(f"\u7167\u7247 SHA256 \u4e0e\u6e05\u5355\u4e0d\u7b26：{photo_id}")
        identifiers.add(photo_id)
        digests.add(digest)
        boxes = []
        for coordinates in row["case_boxes"]:
            x1, y1, x2, y2 = map(float, coordinates)
            if not (0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
                raise ValueError(f"{photo_id} \u7684\u6807\u6ce8\u6846\u5750\u6807\u65e0\u6548：{coordinates}")
            boxes.append([x1, y1, x2, y2])
        with Image.open(BytesIO(content)) as image:
            rgb = ImageOps.exif_transpose(image).convert("RGB")
        metadata = {**row, "brand": row["brand"] or "\u672a\u6807\u6ce8", "scene": row["scene"] or "\u672a\u6807\u6ce8"}
        samples.append(({**metadata, "case_boxes": boxes, "sha256": digest}, rgb))
    return samples


def intersection_over_union(a, b) -> float:
    overlap_w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    overlap_h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    intersection = overlap_w * overlap_h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - intersection
    return intersection / union if union > 0 else 0.0


def score_photo(row: dict, detections: list[dict]) -> dict:
    case_detections = [d for d in detections if d["class_id"] == CASE_ID]
    top_wrong = max((d for d in detections if d["class_id"] != CASE_ID),
                    key=lambda d: d["confidence"], default=None)
    ground_truth = row["case_boxes"]
    matches = {}
    still_available = set(range(len(ground_truth)))
    for detection in sorted(case_detections, key=lambda d: -d["confidence"]):
        candidates = [
            (intersection_over_union(detection["box"], ground_truth[index]), index)
            for index in sorted(still_available)
        ]
        iou, index = max(candidates, key=lambda pair: pair[0], default=(0.0, -1))
        if iou >= MATCH_IOU:
            matches[index] = {"prediction_index": detection["index"], "iou": iou}
            still_available.remove(index)

    cases = []
    for index, box in enumerate(ground_truth):
        match = matches.get(index)
        wrong = None
        if match is None and top_wrong is not None:
            wrong = {
                "prediction_index": top_wrong["index"],
                "class_name": top_wrong["class_name"],
                "confidence": top_wrong["confidence"],
                "iou": intersection_over_union(box, top_wrong["box"]),
            }
        cases.append({
            "box": box,
            "match": match,
            "best_case_iou": max((intersection_over_union(box, d["box"]) for d in case_detections), default=0.0),
            "highest_confidence_wrong_class": wrong,
        })

    if not ground_truth:
        outcome = "false_positive" if case_detections else "clear_negative"
    elif not matches:
        outcome = "missed"
    elif len(matches) == len(ground_truth):
        outcome = "localized"
    else:
        outcome = "partially_localized"
    return {
        **row,
        "outcome": outcome,
        "matches": len(matches),
        "predicted_case_boxes": len(case_detections),
        "cases": cases,
        "predictions": detections,
    }


def summarize(rows: list[dict]) -> dict:
    positives = [row for row in rows if row["case_boxes"]]
    negatives = [row for row in rows if not row["case_boxes"]]
    localized = sum(row["matches"] > 0 for row in positives)
    fully_localized = sum(row["outcome"] == "localized" for row in positives)
    false_alarm_photos = sum(row["outcome"] == "false_positive" for row in negatives)
    true_positives = sum(row["matches"] for row in rows)
    ground_truth = sum(len(row["case_boxes"]) for row in rows)
    predicted = sum(row["predicted_case_boxes"] for row in rows)
    return {
        "photos": len(rows),
        "positive_photos": len(positives),
        "localized_positive_photos": localized,
        "fully_localized_positive_photos": fully_localized,
        "positive_localization_rate": localized / len(positives) if positives else None,
        "negative_photos": len(negatives),
        "negative_photos_with_false_positive": false_alarm_photos,
        "negative_false_positive_rate": false_alarm_photos / len(negatives) if negatives else None,
        "ground_truth_cases": ground_truth,
        "predicted_cases": predicted,
        "true_positive_boxes": true_positives,
        "false_positive_boxes": predicted - true_positives,
        "false_negative_boxes": ground_truth - true_positives,
        "box_precision": true_positives / predicted if predicted else None,
        "box_recall": true_positives / ground_truth if ground_truth else None,
    }


def markdown(report: dict) -> str:
    labels = {
        "localized": "\u5df2\u5b9a\u4f4d",
        "partially_localized": "\u90e8\u5206\u5b9a\u4f4d",
        "missed": "\u6f0f\u68c0",
        "false_positive": "\u9634\u6027\u8bef\u62a5",
        "clear_negative": "\u9634\u6027\u901a\u8fc7",
    }

    def cell(value) -> str:
        return str(value).replace("|", "\\|").replace("\n", " ")

    text = [
        "# \u516c\u5f00\u5b9e\u62cd\u8033\u673a\u76d2\u9a8c\u8bc1",
        "",
        f"\u68c0\u6d4b\u7f6e\u4fe1\u5ea6\u9608\u503c\u4e3a {report['settings']['confidence']:.2f}。"
        f"\u5339\u914d\u8981\u6c42\u540c\u7c7b\u522b\u4e14 IoU ≥ {report['settings']['matching_iou']:.2f}。",
        "",
        "| \u7167\u7247 | \u54c1\u724c | \u573a\u666f | \u6807\u6ce8\u76d2\u6570 | \u9884\u6d4b\u76d2\u6570 | \u5339\u914d\u6570 | \u7ed3\u679c | \u6700\u9ad8\u5206\u8bef\u7c7b\u53ca IoU | \u6765\u6e90 |",
        "| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |",
    ]
    for row in report["photos"]:
        alternatives = [
            f"{alternative['class_name']}（\u5206\u6570 {alternative['confidence']:.2f}，IoU {alternative['iou']:.2f}）"
            for case in row["cases"]
            if (alternative := case["highest_confidence_wrong_class"]) is not None
        ]
        source = f"{cell(row['author'])}，{cell(row['license'])} [\u539f\u9875](<{row['source_page']}>)"
        fields = [
            row["id"], row["brand"], row["scene"], len(row["case_boxes"]),
            row["predicted_case_boxes"], row["matches"], labels[row["outcome"]],
            "、".join(alternatives) if alternatives else "—",
        ]
        text.append("| " + " | ".join([*(cell(field) for field in fields), source]) + " |")
    return "\n".join(text) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--imgsz", type=int, default=512)
    parser.add_argument("--device", default="0")
    args = parser.parse_args()

    manifest, weights, output = args.manifest.resolve(), args.weights.resolve(), args.output_dir.resolve()
    metrics_path, markdown_path = output / "metrics.json", output / "per_photo.md"
    if metrics_path.exists() or markdown_path.exists():
        parser.error(f"\u7ed3\u679c\u5df2\u5b58\u5728，\u8bf7\u53e6\u9009\u8f93\u51fa\u76ee\u5f55：{output}")
    if not 0 < args.confidence <= 1:
        parser.error("\u7f6e\u4fe1\u5ea6\u9608\u503c\u5e94\u4ecb\u4e8e 0 \u548c 1 \u4e4b\u95f4")
    if not weights.is_file():
        parser.error(f"\u627e\u4e0d\u5230\u6743\u91cd：{weights}")
    manifest_bytes = manifest.read_bytes()
    samples = read_samples(manifest, manifest_bytes)

    configure_storage()
    from ultralytics import YOLO

    detector = YOLO(str(weights))
    if detector.names.get(CASE_ID) != CASE_NAME:
        raise ValueError(f"\u6743\u91cd\u4e2d\u7c7b\u522b {CASE_ID} \u5e94\u4e3a {CASE_NAME}：{detector.names}")

    photos = []
    for start in range(0, len(samples), BATCH_SIZE):
        batch = samples[start:start + BATCH_SIZE]
        predictions = detector.predict(
            [image for _, image in batch], imgsz=args.imgsz, conf=args.confidence, device=args.device, verbose=False,
        )
        for (row, image), result in zip(batch, predictions, strict=True):
            boxes = result.boxes
            detections = [
                {"index": index, "class_id": int(cls), "class_name": result.names[int(cls)],
                 "confidence": confidence, "box": box}
                for index, (cls, confidence, box) in enumerate(
                    zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxyn.tolist(), strict=True)
                )
            ]
            photos.append(score_photo({**row, "size": list(image.size)}, detections))

    with weights.open("rb") as file:
        weights_digest = file_digest(file, "sha256").hexdigest()
    report = {
        "manifest": str(manifest),
        "manifest_sha256": sha256(manifest_bytes).hexdigest(),
        "weights": str(weights),
        "weights_sha256": weights_digest,
        "settings": {
            "imgsz": args.imgsz, "confidence": args.confidence, "matching_iou": MATCH_IOU,
            "class_id": CASE_ID, "class_name": CASE_NAME, "device": args.device,
            "matching": "descending-confidence predictions matched to unmatched annotation with highest IoU",
            "coordinates": "normalized xyxy after EXIF orientation",
        },
        "summary": summarize(photos),
        "by_brand": {
            name: summarize([row for row in photos if row["brand"] == name])
            for name in sorted({row["brand"] for row in photos})
        },
        "by_scene": {
            name: summarize([row for row in photos if row["scene"] == name])
            for name in sorted({row["scene"] for row in photos})
        },
        "photos": photos,
    }
    rendered = markdown(report)
    output.mkdir(parents=True, exist_ok=True)
    with metrics_path.open("x", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
        file.write("\n")
    with markdown_path.open("x", encoding="utf-8") as file:
        file.write(rendered)
    print(json.dumps(report["summary"], ensure_ascii=False))
    print(metrics_path)
    print(markdown_path)


if __name__ == "__main__":
    main()
