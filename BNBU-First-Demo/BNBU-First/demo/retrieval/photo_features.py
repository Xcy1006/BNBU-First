"""YOLO detection, Chinese-CLIP features, and item ranking."""

from dataclasses import dataclass
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

MODEL_DIR = Path(__file__).resolve().parent / "models" / "chinese-clip-vit-base-patch16"


def configure_storage():
    demo = MODEL_DIR.parents[2]
    for name, relative in {
        "YOLO_CONFIG_DIR": ".config/ultralytics",
        "HF_HOME": ".cache/huggingface",
        "MPLCONFIGDIR": ".cache/matplotlib",
        "TORCH_HOME": ".cache/torch",
    }.items():
        path = demo / relative
        path.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault(name, str(path))
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")


CATEGORIES = {
    "headphones": "\u5934\u6234\u5f0f\u8033\u673a",
    "earbuds": "\u5165\u8033\u5f0f\u8033\u673a",
    "glasses": "\u773c\u955c",
    "power_bank": "\u5145\u7535\u5b9d",
    "usb_drive": "U\u76d8",
    "watch": "\u624b\u8868",
    "earbud_case": "\u8033\u673a\u76d2",
}


COLORS = ("\u9ed1\u8272", "\u767d\u8272", "\u7070\u8272", "\u94f6\u8272", "\u91d1\u8272", "\u7ea2\u8272", "\u84dd\u8272", "\u7eff\u8272",
          "\u9ec4\u8272", "\u7c89\u8272", "\u7d2b\u8272", "\u6a59\u8272", "\u68d5\u8272", "\u7c73\u8272", "\u900f\u660e")


COLOR_ALIASES = {"\u5496\u5561\u8272": "\u68d5\u8272", "\u8910\u8272": "\u68d5\u8272", "\u94f6\u7070\u8272": "\u94f6\u8272"}


@dataclass
class Photo:
    path: Path
    vector: np.ndarray
    detected_category: str | None
    box: tuple[int, int, int, int] | None
    color: str | None


@dataclass
class IndexedPhoto:
    item_id: str
    photo: Photo


def text_color(text: str) -> str | None:
    for alias, canonical in COLOR_ALIASES.items():
        text = text.replace(alias, canonical)
    matches = [color for color in COLORS if color in text]
    return matches[0] if len(matches) == 1 else None


class Models:
    def __init__(self, weights: Path, device: str, model_dir: Path = MODEL_DIR):
        configure_storage()
        import torch
        from transformers import ChineseCLIPModel, ChineseCLIPProcessor
        from ultralytics import YOLO

        if not weights.is_file():
            raise FileNotFoundError(f"\u627e\u4e0d\u5230\u68c0\u6d4b\u6a21\u578b: {weights}")
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        if device == "cpu":
            torch.set_num_threads(min(torch.get_num_threads(), 4))
        self.torch = torch
        self.device = device
        self.weights = weights
        self.detector = YOLO(str(weights))
        self.clip = ChineseCLIPModel.from_pretrained(
            str(model_dir), local_files_only=True, use_safetensors=False
        ).to(device).eval()
        self.processor = ChineseCLIPProcessor.from_pretrained(
            str(model_dir), local_files_only=True, use_fast=False
        )
        self.color_vectors = {}

    def vectors(self, kind: str, values: list) -> np.ndarray:
        vectors = []
        for offset in range(0, len(values), 12):
            batch = values[offset:offset + 12]
            if kind == "image":
                inputs = self.processor(images=batch, return_tensors="pt")
            else:
                inputs = self.processor(
                    text=batch, padding=True, truncation=True, return_tensors="pt",
                    max_length=self.clip.config.text_config.max_position_embeddings,
                )
            inputs = inputs.to(self.device)
            with self.torch.inference_mode():
                if kind == "image":
                    features = self.clip.get_image_features(**inputs)
                else:
                    # Chinese-CLIP forward projects CLS directly. The installed
                    # Transformers get_text_features() expects a disabled pooler.
                    tokens = self.clip.text_model(**inputs).last_hidden_state
                    features = self.clip.text_projection(tokens[:, 0, :])
                normalized = self.torch.nn.functional.normalize(features, dim=-1)
                vectors.append(normalized.float().cpu().numpy())
        return np.concatenate(vectors, axis=0)

    def colors(self, vectors: np.ndarray, categories: list[str | None]) -> list[str | None]:
        result = [None] * len(categories)
        for category in set(categories):
            noun = CATEGORIES.get(category, "\u7269\u54c1")
            if noun not in self.color_vectors:
                texts = [f"\u7167\u7247\u91cc\u7684{noun}\u4e3b\u8981\u662f{color}\u7684" for color in COLORS]
                self.color_vectors[noun] = self.vectors("text", texts)
            indices = [i for i, name in enumerate(categories) if name == category]
            scores = vectors[indices] @ self.color_vectors[noun].T
            for index, row in zip(indices, scores, strict=True):
                best = int(np.argmax(row))
                second = np.partition(row, -2)[-2]
                if row[best] - second >= 0.008:
                    result[index] = COLORS[best]
        return result

    def photos(self, paths: list[Path], *, preferred_category: str | None = None) -> list[Photo]:
        photos = []
        for offset in range(0, len(paths), 12):
            batch = paths[offset:offset + 12]
            images = []
            for path in batch:
                with Image.open(path) as image:
                    images.append(ImageOps.exif_transpose(image).convert("RGB"))
            results = self.detector.predict(
                images, imgsz=512, conf=0.25, device=self.device, verbose=False
            )
            crops, boxes, categories = [], [], []
            for image, prediction in zip(images, results, strict=True):
                candidates = prediction.boxes
                if preferred_category:
                    class_id = next((i for i, name in prediction.names.items() if name == preferred_category), None)
                    candidates = candidates[candidates.cls == class_id] if class_id is not None else candidates[:0]
                if len(candidates) == 0:
                    crops.append(image)
                    boxes.append(None)
                    categories.append(None)
                    continue
                best = candidates[int(candidates.conf.argmax())]
                x1, y1, x2, y2 = best.xyxy[0].tolist()
                padx, pady = (x2 - x1) * 0.08, (y2 - y1) * 0.08
                box = (
                    max(0, math.floor(x1 - padx)), max(0, math.floor(y1 - pady)),
                    min(image.width, math.ceil(x2 + padx)), min(image.height, math.ceil(y2 + pady)),
                )
                crops.append(image.crop(box))
                boxes.append(box)
                categories.append(prediction.names[int(best.cls.item())])
            vectors = self.vectors("image", crops)
            colors = self.colors(vectors, categories)
            photos.extend(
                Photo(path, vector, category, box, color)
                for path, vector, category, box, color in zip(
                    batch, vectors, categories, boxes, colors, strict=True
                )
            )
        return photos


def rank_items(
    index: list[IndexedPhoto], vector: np.ndarray, color: str | None = None,
    color_weight: float = 0, single_view: bool = False, pooling: str = "max",
) -> list[dict]:
    best = {}
    view_scores = {}
    for entry in index:
        if single_view and entry.item_id in best:
            continue
        photo = entry.photo
        similarity = float(photo.vector @ vector)
        score = similarity + (color_weight if color and photo.color == color else 0)
        view_scores.setdefault(entry.item_id, []).append(score)
        if entry.item_id not in best or score > best[entry.item_id]["score"]:
            best[entry.item_id] = {
                "item_id": entry.item_id, "score": score, "similarity": similarity,
                "image": str(photo.path), "category": photo.detected_category,
                "box": photo.box, "color": photo.color,
            }
    for item_id, result in best.items():
        if pooling == "mean":
            result["score"] = sum(view_scores[item_id]) / len(view_scores[item_id])
        elif pooling == "max_mean":
            average = sum(view_scores[item_id]) / len(view_scores[item_id])
            result["score"] = (result["score"] + average) / 2
    return sorted(best.values(), key=lambda row: (-row["score"], row["item_id"]))
