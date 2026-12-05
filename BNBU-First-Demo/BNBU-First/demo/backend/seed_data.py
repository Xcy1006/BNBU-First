"""Initialize the demo catalog from its packaged real photos."""
import argparse
import json
from pathlib import Path

from . import config, database as db


def seed(force_reset: bool = False):
    db.init_db()
    catalog_path = Path(config.PROJECT_ROOT) / "demo_data" / "demo_catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    upload_root = Path(config.UPLOAD_DIR).resolve()

    with db.get_conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not force_reset and conn.execute("SELECT 1 FROM items LIMIT 1").fetchone():
            return
        for photo in catalog["photos"]:
            path = (upload_root / photo["path"]).resolve()
            if not path.is_relative_to(upload_root) or not path.is_file():
                raise FileNotFoundError(path)
        if force_reset:
            for table in ("claims", "photo_embeddings", "photos", "items"):
                conn.execute(f"DELETE FROM {table}")
        conn.executemany(
            """INSERT INTO items (item_id, title, description, category, building,
                   room, storage_location, map_x, map_y, contact, status, created_at)
               VALUES (:item_id, :title, :description, :category, :building,
                   :room, :storage_location, :map_x, :map_y, :contact, :status, :created_at)""",
            [{**item, "status": "\u5f85\u9886\u53d6"} for item in catalog["items"]],
        )
        conn.executemany(
            """INSERT INTO photos (item_id, path, is_primary)
               VALUES (:item_id, :path, :is_primary)""",
            catalog["photos"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="Reset catalog records and claims")
    seed(parser.parse_args().reset)

