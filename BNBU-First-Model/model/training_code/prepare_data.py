"""Build the reported seven-class split from the original labels."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import file_digest
from itertools import combinations
import json
from math import isfinite
from pathlib import Path
import random
import shutil

from PIL import Image
import yaml

from model.training_code.paths import ROOT as PROJECT, TRAINING_DATA

CLASSES = ("headphones", "earbuds", "glasses", "power_bank", "usb_drive", "watch", "earbud_case")
CASE = PROJECT / "original_data" / "earbud-case-dataset-1000-real 2" / "earbud-case-dataset-1000-real"
ANCHORS = PROJECT / "data_preparation_metadata" / "split_anchors.json"
OVERRIDES = PROJECT / "data_preparation_metadata" / "frozen_label_overrides.json"


SPLIT_RATIO = {"train": 0.8, "val": 0.1, "test": 0.1}


SEED = 42


PHASH_DISTANCE = 4


@dataclass(frozen=True)
class Sample:
    image: Path
    labels: list[tuple[int, float, float, float, float]]
    fingerprint: int

    @property
    def classes(self) -> set[int]:
        return {row[0] for row in self.labels}


def image_fingerprint(source: Path) -> int:
    import cv2
    import numpy as np
    from PIL import Image

    with Image.open(source) as image:
        grayscale = image.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    dct = cv2.dct(np.asarray(grayscale, dtype=np.float32))
    coefficients = dct[:8, :8].ravel()[1:]
    return sum(int(bit) << i for i, bit in enumerate(coefficients > np.median(coefficients)))


def group_similar_photos(samples: list[Sample]) -> list[list[Sample]]:
    # Group visually near-identical photos before splitting them for evaluation.
    links = list(range(len(samples)))

    def find(index: int) -> int:
        while links[index] != index:
            links[index] = links[links[index]]
            index = links[index]
        return index

    fingerprints = [sample.fingerprint for sample in samples]
    for a, b in combinations(range(len(samples)), 2):
        if (fingerprints[a] ^ fingerprints[b]).bit_count() <= PHASH_DISTANCE:
            links[find(b)] = find(a)

    groups = defaultdict(list)
    for index, sample in enumerate(samples):
        groups[find(index)].append(sample)
    return list(groups.values())


def split_samples(groups: list[list[Sample]]) -> dict[str, list[Sample]]:
    available = Counter(category for group in groups for s in group for category in s.classes)
    assigned = {split: Counter() for split in SPLIT_RATIO}
    splits = {split: [] for split in SPLIT_RATIO}
    random.Random(SEED).shuffle(groups)
    for group in sorted(groups, key=len, reverse=True):
        labels = Counter(category for sample in group for category in sample.classes)
        split = max(
            splits,
            key=lambda name: sum(
                n * (SPLIT_RATIO[name] - assigned[name][category] / available[category])
                for category, n in labels.items()
            ),
        )
        splits[split].extend(group)
        assigned[split].update(labels)
    return splits


SOURCES = (
    ("earphone_1", "images", "labels", {0: 0, 1: 1, 6: 6}),
    ("glasses-checked", "images", "labels", {0: 2}),
    ("powerbank_checked", "images", "labels", {0: 3}),
    ("usb_checked _", "images", "labels", {0: 4}),
    ("watch_verified", "jpg", "labels", {0: 5}),
)


CASE_IDS = {"earbud": 1, "earbuds": 1, "earbud_case": 6}


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def box(category, left, top, right, bottom, path, clipped):
    if not all(isfinite(v) for v in (left, top, right, bottom)):
        raise ValueError(f"Non-finite box in {path}")
    if min(left, top) < -1e-8 or max(right, bottom) > 1 + 1e-8:
        clipped[str(path.relative_to(PROJECT))] += 1
    left, top, right, bottom = max(0., left), max(0., top), min(1., right), min(1., bottom)
    if left >= right or top >= bottom:
        raise ValueError(f"Empty box in {path}")
    return category, (left + right) / 2, (top + bottom) / 2, right - left, bottom - top


def read_txt(path, classes, clipped):
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            category, x, y, w, h = line.split()
            x, y, w, h = map(float, (x, y, w, h))
            rows.append(box(classes[int(category)], x-w/2, y-h/2, x+w/2, y+h/2, path, clipped))
    return rows


def read_json(label, image, clipped):
    doc = json.loads(label.read_text(encoding="utf-8-sig"))
    with Image.open(image) as im:
        w, h = im.size
        if im.getexif().get(274, 1) != 1:
            raise ValueError(f"Unexpected image orientation in {image}")
    if Path(doc["imagePath"]).name != image.name or (doc["imageWidth"], doc["imageHeight"]) != (w, h):
        raise ValueError(f"Image fields do not match {image}")
    rows = []
    for shape in doc["shapes"]:
        if shape["shape_type"] != "rectangle":
            raise ValueError(f"Expected a rectangle in {label}")
        (x1, y1), (x2, y2) = shape["points"]
        rows.append(box(CASE_IDS[shape["label"]], min(x1,x2)/w, min(y1,y2)/h,
                        max(x1,x2)/w, max(y1,y2)/h, label, clipped))
    return rows


def build(destination):
    if destination.exists():
        raise FileExistsError(destination)
    clipped = Counter()
    sources = Counter()
    records = {}
    for folder, images_dir, labels_dir, classes in SOURCES:
        root = PROJECT / "original_data" / folder
        pictures = {p.stem: p for p in (root / images_dir).glob("*.jpg")}
        labels = {p.stem: p for p in (root / labels_dir).glob("*.txt")}
        if not pictures or pictures.keys() != labels.keys():
            raise ValueError(f"Images and TXT files do not match in {root}")
        for key, image in sorted(pictures.items()):
            sha = digest(image)
            if sha in records:
                raise ValueError(f"Duplicate among the selected TXT sources: {records[sha][0]} and {image}")
            records[sha] = (image, labels[key], read_txt(labels[key], classes, clipped))
            sources[folder] += 1

    duplicates = []
    case_hashes = set()
    overrides = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    selected = sorted(CASE.glob("*.json"))
    if not selected:
        raise ValueError(f"No LabelMe JSON labels in {CASE}")
    for label in selected:
        image = label.with_suffix(".jpg")
        sha = digest(image)
        if sha in case_hashes:
            raise ValueError(f"Duplicate inside the JSON source: {image}")
        case_hashes.add(sha)
        if sha in records:
            saved, annotation, rows = records[sha]
            if "earphone_1" not in saved.parts:
                raise ValueError(f"Case image matches an unexpected source: {saved} and {image}")
            duplicates.append({"case_image": str(image.relative_to(PROJECT)),
                               "used_image": str(saved.relative_to(PROJECT)),
                               "used_label": str(annotation.relative_to(PROJECT)),
                               "earphone_label_has_case": any(row[0] == 6 for row in rows)})
        else:
            rows = read_json(label, image, clipped)
            if sha in overrides:
                override = overrides[sha]
                if label.relative_to(PROJECT).as_posix() != override["label_source"]:
                    raise ValueError(f"Unexpected source for a frozen annotation: {label}")
                rows = [(int(row[0]), *(float(value) for value in row[1:])) for row in override["frozen_boxes"]]
            records[sha] = (image, label, rows)
            sources["earbud_case_json"] += 1

    anchors = json.loads(ANCHORS.read_text(encoding="utf-8"))
    samples = [Sample(image, rows, image_fingerprint(image)) for image, _, rows in records.values()]
    groups = group_similar_photos(samples)
    sha_by_path = {image: sha for sha, (image, _, _) in records.items()}
    splits = {name: [] for name in SPLIT_RATIO}
    free, moved = [], []
    for group in groups:
        assigned = {anchors.get(sha_by_path[s.image]) for s in group} - {None}
        if not assigned:
            free.append(group)
            continue
        split = next(name for name in ("test", "val", "train") if name in assigned)
        splits[split].extend(group)
        for s in group:
            previous = anchors.get(sha_by_path[s.image])
            if previous and previous != split:
                moved.append({"file": s.image.name, "from": previous, "to": split})
    for split, subset in split_samples(free).items():
        splits[split].extend(subset)

    staging = destination
    staging.mkdir()
    by_split = {}
    manifest = []
    for split, subset in splits.items():
        image_dir, label_dir = (staging / category / split for category in ("images", "labels"))
        image_dir.mkdir(parents=True)
        label_dir.mkdir(parents=True)
        boxes, class_images = Counter(), Counter()
        for sample in subset:
            image = image_dir / sample.image.name
            label = label_dir / f"{image.stem}.txt"
            if image.exists() or label.exists():
                raise FileExistsError(image)
            shutil.copy2(sample.image, image)
            label.write_text("".join(" ".join((str(row[0]), *(f"{v:.10g}" for v in row[1:]))) + "\n"
                                     for row in sample.labels), encoding="utf-8")
            boxes.update(row[0] for row in sample.labels)
            class_images.update(sample.classes)
            sha = sha_by_path[sample.image]
            manifest.append({"image": image.relative_to(staging).as_posix(),
                             "source": records[sha][0].relative_to(PROJECT).as_posix(),
                             "label_source": records[sha][1].relative_to(PROJECT).as_posix(), "sha256": sha})
        if any(boxes[i] == 0 for i in range(len(CLASSES))):
            raise ValueError(f"Missing a class making {split}")
        by_split[split] = {"images": len(subset), "boxes": dict(zip(CLASSES, (boxes[i] for i in range(7)))),
                           "images_per_class": dict(zip(CLASSES, (class_images[i] for i in range(7))))}

    config = {name: f"images/{name}" for name in splits}
    config["names"] = dict(enumerate(CLASSES))
    (staging / "data.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    report = {"sources_selected": dict(sources), "case_jsons": len(selected),
              "case_photos_without_json": len(list(CASE.glob('*.jpg'))) - len(selected),
              "exact_duplicates_using_earphone_labels": duplicates, "clipped_boxes": dict(clipped),
              "phash_groups": len(groups), "previous_split_moves": moved, "splits": by_split}
    for name, value in (("data_audit.json", report), ("manifest.json", manifest)):
        (staging / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"case_jsons": len(selected), "duplicates": len(duplicates), "previous_split_moves": len(moved),
                      "clipped_boxes": sum(clipped.values()), "splits": by_split}, ensure_ascii=False, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=TRAINING_DATA)
    args = parser.parse_args()
    build(args.output.resolve())


if __name__ == "__main__":
    main()
