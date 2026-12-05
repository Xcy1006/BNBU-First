"""Reuse the integrated image model and ranking with BNBU's photo catalog."""

from functools import cache
from hashlib import file_digest
from pathlib import Path
from threading import Lock
import logging
import os

from retrieval import photo_features

from . import config, database as db


log = logging.getLogger(__name__)
_lock = Lock()
_formats = ("JPEG", "PNG", "WEBP", "GIF", "BMP")
_suffixes = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
_clip_files = ("pytorch_model.bin", "config.json", "preprocessor_config.json", "vocab.txt")


def model_files_ready() -> bool:
    clip = config.RETRIEVAL_DIR / "models" / "chinese-clip-vit-base-patch16"
    return (config.PHOTO_WEIGHTS.is_file()
            and all((clip / name).is_file() for name in _clip_files))


@cache
def _implementation():
    if not model_files_ready():
        raise FileNotFoundError("\u627e\u4e0d\u5230\u7167\u7247\u68c0\u7d22\u6240\u9700\u7684\u6574\u5408\u7248\u4ee3\u7801\u6216\u6a21\u578b\u6587\u4ef6")
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")

    with config.PHOTO_WEIGHTS.open("rb") as weights:
        detector_hash = file_digest(weights, "sha256").hexdigest()
    clip = config.RETRIEVAL_DIR / "models" / "chinese-clip-vit-base-patch16" / "pytorch_model.bin"
    clip_info = clip.stat()
    model_key = f"yolo-clip-b16-v1:{detector_hash}:{clip_info.st_size}:{clip_info.st_mtime_ns}"
    return model_key


@cache
def _models():
    model_dir = config.RETRIEVAL_DIR / "models" / "chinese-clip-vit-base-patch16"
    return photo_features.Models(config.PHOTO_WEIGHTS, config.PHOTO_DEVICE, model_dir)


def check_image(path: Path) -> None:
    """Decode the file before sending it to the model."""
    from PIL import Image

    try:
        with Image.open(path, formats=_formats) as image:
            if image.width * image.height > 30_000_000:
                raise ValueError("\u56fe\u7247\u50cf\u7d20\u8fc7\u5927，\u8bf7\u7f29\u5c0f\u540e\u91cd\u8bd5。")
            image.load()
    except (OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise ValueError("\u8bf7\u4e0a\u4f20\u53ef\u4ee5\u6253\u5f00\u7684 JPG、PNG、WEBP、GIF \u6216 BMP \u56fe\u7247。") from error


def _refresh_vectors(item_id=None):
    """Find new uploads and backfill vectors after an upload or model change."""
    model_key = _implementation()
    with db.get_conn() as conn:
        rows = conn.execute(
            """
            SELECT p.id, p.item_id, p.path, e.vector
            FROM photos p JOIN items i ON p.item_id = i.item_id
            LEFT JOIN photo_embeddings e ON p.id = e.photo_id AND e.model_key = ?
            WHERE (? IS NULL OR p.item_id = ?)
            ORDER BY p.id
            """, (model_key, item_id, item_id),
        ).fetchall()

    upload_root = Path(config.UPLOAD_DIR).resolve()
    entries, pending = [], []
    for row in rows:
        path = (upload_root / row["path"]).resolve()
        if path.suffix.lower() not in _suffixes or not path.is_relative_to(upload_root) or not path.is_file():
            continue
        if row["vector"] is not None:
            entries.append((row, row["vector"]))
            continue
        try:
            check_image(path)
        except ValueError:
            log.warning("Skipping unreadable stored photo: %s", row["path"])
            continue
        pending.append((row, path))

    if pending:
        photos = _models().photos([path for _, path in pending])
        new = [(row, photo.vector.astype("<f4", copy=False).tobytes())
               for (row, _), photo in zip(pending, photos, strict=True)]
        with db.get_conn() as conn:
            conn.executemany(
                """INSERT INTO photo_embeddings(photo_id, model_key, vector) VALUES (?, ?, ?)
                   ON CONFLICT(photo_id) DO UPDATE SET model_key=excluded.model_key, vector=excluded.vector""",
                [(row["id"], model_key, vector) for row, vector in new],
            )
        entries.extend(new)
    return sorted(entries, key=lambda entry: entry[0]["id"])


def index_item(item_id: str) -> int:
    with _lock:
        return len(_refresh_vectors(item_id))


def search(path: Path) -> list[dict]:
    import numpy as np

    with _lock:
        rows = _refresh_vectors()
        if not rows:
            return []
        index = [photo_features.IndexedPhoto(row["item_id"], photo_features.Photo(
            Path(row["path"]), np.frombuffer(vector, dtype="<f4"), None, None, None,
        )) for row, vector in rows]
        query = _models().photos([path])[0]
    return photo_features.rank_items(index, query.vector)
