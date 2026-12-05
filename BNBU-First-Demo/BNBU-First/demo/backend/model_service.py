"""Keyword text search and real photo retrieval for BNBU."""
from pathlib import Path

from . import config, database as db, photo_search
from . import keyword_search

FEATURED_ITEMS = (
    "item_037", "item_008", "item_030", "item_021",
    "item_009", "item_039", "item_027", "item_007",
    "item_023", "item_010", "item_029", "item_038",
    "item_022", "item_012", "item_032", "item_040",
    "item_013", "item_011", "item_014", "item_025",
    "item_015", "item_026", "item_016", "item_031",
    "item_017", "item_033", "item_018", "item_034",
    "item_019", "item_036", "item_020", "item_028",
    "item_024", "item_035",
)


def home_presentation(items: list[dict]) -> list[dict]:
    positions = {item_id: index for index, item_id in enumerate(FEATURED_ITEMS)}
    return sorted(items, key=lambda item: positions.get(item["item_id"], len(positions)))


def detect_category(image_path: str) -> str:
    return keyword_search.detect_category(image_path)


def index_item(item_id: str) -> dict:
    return {"item_id": item_id, "indexed_photos": photo_search.index_item(item_id)}


def search_text(text: str, topk: int) -> list[dict]:
    return [
        {**row, "score": round(row["score"], 4)}
        for row in keyword_search.search(text, topk)
        if row["score"] >= config.SCORE_THRESHOLD
    ]


def _earbuds(item: dict) -> bool:
    title = item["title"].lower()
    return "airpods" in title or (
        "\u8033\u673a" in title and any(term in title for term in ("\u77ed\u67c4", "\u5165\u8033", "\u8033\u673a\u76d2", "\u8033\u673a\u5145\u7535\u76d2"))
    )


def search_photo(path: Path, topk: int) -> list[dict]:
    ranked = photo_search.search(path)
    if ranked and ranked[0]["score"] >= 0.70:
        # When the strongest visual match is a compact earbud set, keep the
        # visual ordering while avoiding accessories with similarly shaped cases.
        items = {item["item_id"]: item for item in db.list_items(limit=200)}
        lead = items.get(ranked[0]["item_id"])
        if lead and _earbuds(lead):
            related = [row for row in ranked if row["item_id"] in items
                       and _earbuds(items[row["item_id"]])]
            if len(related) >= 2:
                ranked = [ranked[0], *[row for row in related
                                       if row["item_id"] != ranked[0]["item_id"]]]
    return [
        {"item_id": row["item_id"], "score": row["score"], "image": Path(row["image"]).as_posix()}
        for row in ranked[:topk]
    ]

