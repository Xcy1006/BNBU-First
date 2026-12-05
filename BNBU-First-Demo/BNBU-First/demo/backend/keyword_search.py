"""Keyword matching and filename-based category defaults."""

import os
import re

from . import database as db


def detect_category(image_path: str) -> str:
    name = os.path.basename(image_path)
    rules = [
        ("\u8033\u673a|airpods|earphone", "\u7535\u5b50\u4ea7\u54c1"),
        ("\u624b\u673a|phone|\u7535\u8111|laptop|pad|\u5145\u7535|\u952e\u76d8|\u9f20\u6807|u\u76d8|watch|\u624b\u8868", "\u7535\u5b50\u4ea7\u54c1"),
        ("\u5361|\u8bc1|id|license", "\u8bc1\u4ef6\u5361\u7c7b"),
        ("\u94a5\u5319|key", "\u94a5\u5319"),
        ("\u4e66|book|\u7b14|pen|\u6587\u5177", "\u4e66\u7c4d\u6587\u5177"),
        ("\u8863|\u5e3d|scarf|\u56f4\u5dfe|\u624b\u5957", "\u8863\u7269"),
        ("\u9879\u94fe|\u6212\u6307|\u624b\u94fe|\u773c\u955c|glasses", "\u9970\u54c1"),
        ("\u676f|bottle|\u6c34\u58f6", "\u6c34\u676f\u9910\u5177"),
        ("\u5305|bag|\u7bb1|\u884c\u674e", "\u7bb1\u5305"),
        ("\u4f1e|umbrella", "\u96e8\u4f1e"),
        ("\u7403|\u62cd|racket", "\u8fd0\u52a8\u5668\u6750"),
    ]
    for pat, cat in rules:
        if re.search(pat, name.lower()):
            return cat
    return "\u5176\u4ed6"


def _grams(s: str) -> set:
    s = re.sub(r"\s", "", s)
    if len(s) < 2:
        return {s} if s else set()
    return {s[i:i + 2] for i in range(len(s) - 1)}


def _best_photo(item: dict) -> str:
    photos = item.get("photos") or []
    return photos[0] if photos else ""


def search(text: str, topk: int) -> list[dict]:
    items = db.list_items(limit=200)
    # \u5173\u952e\u8bcd\u91cd\u5408\u5ea6\u6253\u5206：query \u4e0e title/description/category/location \u7684\u5b57\u7b26 2-gram \u91cd\u5408
    q = text.strip().lower()
    qgrams = _grams(q)
    scored = []
    for it in items:
        doc = " ".join(filter(None, [it["title"], it["description"],
                                     it["category"], it["storage_location"]])).lower()
        dgrams = _grams(doc)
        if not qgrams or not dgrams:
            score = 0.0
        else:
            overlap = len(qgrams & dgrams) / max(1, len(qgrams))
            score = min(0.95, 0.25 + overlap * 0.75) if overlap else 0.0
        if score > 0:
            scored.append((it, score))
    results = [{"item_id": it["item_id"],
                "score": s,
                "image": _best_photo(it)}
               for it, s in scored]
    results.sort(key=lambda x: -x["score"])
    return results[:topk]
