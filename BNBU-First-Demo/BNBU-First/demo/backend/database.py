# -*- coding: utf-8 -*-
"""SQLite \u6570\u636e\u5c42（\u7ec4\u5458 3 \u53f7\u8d1f\u8d23\u7684\u6a21\u5757）。

\u8868\u7ed3\u6784：
  items  : \u7269\u54c1\u4e3b\u8868，item_id \u4e3a\u4e3b\u952e
  photos : \u7269\u54c1\u7167\u7247，\u4e00\u4e2a item \u591a\u5f20\u7167\u7247\u5171\u7528\u540c\u4e00\u4e2a item_id
  claims : \u9886\u53d6\u7533\u8bf7\u8bb0\u5f55
"""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from . import config, locations as loc

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    item_id          TEXT PRIMARY KEY,
    title            TEXT NOT NULL,
    description      TEXT DEFAULT '',
    category         TEXT DEFAULT '\u5176\u4ed6',
    building         TEXT DEFAULT '',
    room             TEXT DEFAULT '',
    storage_location TEXT NOT NULL,
    map_x            REAL,
    map_y            REAL,
    contact          TEXT DEFAULT '',
    status           TEXT DEFAULT '\u5f85\u9886\u53d6',
    created_at       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS photos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id    TEXT NOT NULL,
    path       TEXT NOT NULL,          -- \u76f8\u5bf9 uploads/ \u7684\u8def\u5f84，\u5982 item_001/front.jpg
    is_primary INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS claims (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id     TEXT NOT NULL,
    claimant    TEXT NOT NULL,
    contact     TEXT NOT NULL,
    message     TEXT DEFAULT '',
    created_at  TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pending',
    reviewed_at TEXT,
    review_note TEXT NOT NULL DEFAULT '',
    claim_key_hash TEXT
);

CREATE TABLE IF NOT EXISTS photo_embeddings (
    photo_id INTEGER PRIMARY KEY REFERENCES photos(id) ON DELETE CASCADE,
    model_key TEXT NOT NULL,
    vector BLOB NOT NULL
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(claims)")}
        for name, definition in (
            ("status", "TEXT NOT NULL DEFAULT 'pending'"),
            ("reviewed_at", "TEXT"),
            ("review_note", "TEXT NOT NULL DEFAULT ''"),
            ("claim_key_hash", "TEXT"),
        ):
            if name not in columns:
                conn.execute(f"ALTER TABLE claims ADD COLUMN {name} {definition}")
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS one_approved_claim_per_item "
            "ON claims(item_id) WHERE status='approved'"
        )


def next_item_id() -> str:
    """\u751f\u6210 item_001、item_002 … \u81ea\u589e\u7f16\u53f7。"""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT item_id FROM items ORDER BY CAST(substr(item_id,6) AS INTEGER) DESC LIMIT 1"
        ).fetchone()
    if not row:
        return "item_001"
    return f"item_{int(row['item_id'].split('_')[1]) + 1:03d}"


# ---------------- \u7269\u54c1 ----------------

def insert_item(data: dict, photo_paths: list) -> str:
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO items (item_id, title, description, category, building, room,
               storage_location, map_x, map_y, contact, status, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                data["item_id"], data["title"], data.get("description", ""),
                data.get("category", "\u5176\u4ed6"), data.get("building", ""),
                data.get("room", ""), data["storage_location"],
                data.get("map_x"), data.get("map_y"),
                data.get("contact", ""), data.get("status", "\u5f85\u9886\u53d6"),
                data.get("created_at", datetime.now().isoformat(timespec="seconds")),
            ),
        )
        for i, p in enumerate(photo_paths):
            conn.execute(
                "INSERT INTO photos (item_id, path, is_primary) VALUES (?,?,?)",
                (data["item_id"], p, 1 if i == 0 else 0),
            )
    return data["item_id"]


def row_to_item(row, with_photos: bool = False) -> dict:
    item = dict(row)
    if with_photos:
        item["photos"] = get_photo_paths(item["item_id"])
    return item


def get_item(item_id: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM items WHERE item_id=?", (item_id,)).fetchone()
        if not row:
            return None
        return row_to_item(row, with_photos=True)


def list_items(status: str | None = None, category: str | None = None,
               building: str | None = None, q: str | None = None,
               limit: int = 100, *, active_only: bool = False) -> list:
    sql = "SELECT * FROM items WHERE 1=1"
    args: list = []
    if status:
        sql += " AND status=?"; args.append(status)
    if active_only:
        sql += " AND status IN (?,?)"
        args.extend((loc.STATUS_PENDING, loc.STATUS_CLAIMED))
    if category:
        sql += " AND category=?"; args.append(category)
    if building:
        sql += " AND building=?"; args.append(building)
    if q:
        sql += " AND (title LIKE ? OR description LIKE ? OR storage_location LIKE ?)"
        args += [f"%{q}%"] * 3
    sql += " ORDER BY created_at DESC LIMIT ?"
    args.append(limit)
    with get_conn() as conn:
        rows = conn.execute(sql, args).fetchall()
        items = []
        for r in rows:
            it = dict(r)
            it["cover"] = get_primary_photo(it["item_id"])
            items.append(it)
        return items


def update_status(item_id: str, status: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("UPDATE items SET status=? WHERE item_id=?", (status, item_id))
        return cur.rowcount > 0


# ---------------- \u7167\u7247 ----------------

def add_photo(item_id: str, path: str, is_primary: bool = False):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO photos (item_id, path, is_primary) VALUES (?,?,?)",
            (item_id, path, 1 if is_primary else 0),
        )


def get_photo_paths(item_id: str) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT path FROM photos WHERE item_id=? ORDER BY is_primary DESC, id ASC",
            (item_id,),
        ).fetchall()
        return [r["path"] for r in rows]


def get_primary_photo(item_id: str) -> str | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT path FROM photos WHERE item_id=? ORDER BY is_primary DESC, id ASC LIMIT 1",
            (item_id,),
        ).fetchone()
        return row["path"] if row else None


# ---------------- \u9886\u53d6\u7533\u8bf7 ----------------

def add_claim(item_id: str, claimant: str, contact: str, message: str, *, claim_key_hash: str | None = None) -> int:
    """Store the application and item status in one transaction."""
    with get_conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        item = conn.execute("SELECT status FROM items WHERE item_id=?", (item_id,)).fetchone()
        if item is None:
            raise LookupError("\u7269\u54c1\u4e0d\u5b58\u5728")
        if item["status"] == loc.STATUS_DONE:
            raise ValueError("\u8be5\u7269\u54c1\u5df2\u5b8c\u6210\u9886\u53d6，\u4e0d\u80fd\u518d\u63d0\u4ea4\u7533\u8bf7")
        cur = conn.execute(
            """INSERT INTO claims (item_id, claimant, contact, message, created_at, status, claim_key_hash)
               VALUES (?,?,?,?,?,'pending',?)""",
            (item_id, claimant, contact, message,
             datetime.now().isoformat(timespec="seconds"), claim_key_hash),
        )
        conn.execute("UPDATE items SET status=? WHERE item_id=?",
                     (loc.STATUS_CLAIMED, item_id))
        return cur.lastrowid


def get_claims(item_id: str) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT id, item_id, claimant, contact, message, created_at, status, reviewed_at, review_note
               FROM claims WHERE item_id=? ORDER BY created_at DESC, id DESC""", (item_id,)
        ).fetchall()
        return [dict(r) for r in rows]



def _review_result(conn, item_id: str, claim_id: int) -> dict:
    item = conn.execute("SELECT status FROM items WHERE item_id=?", (item_id,)).fetchone()
    claim = conn.execute("SELECT status FROM claims WHERE id=?", (claim_id,)).fetchone()
    pending = conn.execute(
        "SELECT COUNT(*) FROM claims WHERE item_id=? AND status='pending'", (item_id,),
    ).fetchone()[0]
    return {"item_id": item_id, "claim_id": claim_id,
            "status": item["status"], "claim_status": claim["status"],
            "pending_claim_count": pending}


def _refresh_waiting_status(conn, item_id: str) -> str:
    pending = conn.execute(
        "SELECT 1 FROM claims WHERE item_id=? AND status='pending' LIMIT 1", (item_id,),
    ).fetchone()
    status = loc.STATUS_CLAIMED if pending else loc.STATUS_PENDING
    conn.execute("UPDATE items SET status=? WHERE item_id=?", (status, item_id))
    return status


def cancel_claim(item_id: str, *, claim_key_hash: str | None, claimant: str, contact: str) -> str:
    with get_conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        item = conn.execute("SELECT status FROM items WHERE item_id=?", (item_id,)).fetchone()
        if item is None:
            raise LookupError("\u7269\u54c1\u4e0d\u5b58\u5728")
        if item["status"] == loc.STATUS_DONE:
            raise ValueError("\u7269\u54c1\u5df2\u5b8c\u6210\u9886\u53d6")

        query = "SELECT id, status FROM claims WHERE item_id=?"
        if claimant and contact:
            query += " AND claimant=? AND contact=? AND (claim_key_hash=? OR claim_key_hash IS NULL)"
            params = (item_id, claimant, contact, claim_key_hash)
        else:
            query += " AND claim_key_hash=?"
            params = (item_id, claim_key_hash)
        claim = conn.execute(query + " ORDER BY id DESC LIMIT 1", params).fetchone()
        if claim is None or claim["status"] != "pending":
            raise ValueError("\u627e\u4e0d\u5230\u53ef\u53d6\u6d88\u7684\u7533\u8bf7。\u53ef\u586b\u5199\u539f\u7533\u8bf7\u7684\u59d3\u540d\u548c\u8054\u7cfb\u65b9\u5f0f\u518d\u8bd5。")
        conn.execute(
            "UPDATE claims SET status='cancelled', reviewed_at=?, review_note=? WHERE id=?",
            (datetime.now().isoformat(timespec="seconds"), "\u7533\u8bf7\u4eba\u5df2\u53d6\u6d88\u7533\u8bf7", claim["id"]),
        )
        return _refresh_waiting_status(conn, item_id)


def review_claim(item_id: str, claim_id: int, decision: str) -> dict:
    """Only one applicant can be approved; repeated identical reviews are safe."""
    if decision not in ("approve", "reject"):
        raise ValueError("\u8bf7\u9009\u62e9\u5141\u8bb8\u9886\u53d6\u6216\u4e0d\u5141\u8bb8")
    target = "approved" if decision == "approve" else "rejected"
    with get_conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        claim = conn.execute(
            """SELECT c.status AS claim_status, i.status AS item_status
               FROM claims c JOIN items i ON i.item_id=c.item_id
               WHERE c.id=? AND c.item_id=?""", (claim_id, item_id),
        ).fetchone()
        if claim is None:
            raise LookupError("\u627e\u4e0d\u5230\u8be5\u7269\u54c1\u7684\u9886\u53d6\u7533\u8bf7")
        if claim["claim_status"] != "pending":
            if claim["claim_status"] == target:
                return _review_result(conn, item_id, claim_id)
            raise ValueError("\u8be5\u7533\u8bf7\u5df2\u5ba1\u6838，\u8bf7\u5237\u65b0\u540e\u67e5\u770b\u7ed3\u679c")
        if claim["item_status"] == loc.STATUS_DONE:
            raise ValueError("\u8be5\u7269\u54c1\u5df2\u5b8c\u6210\u9886\u53d6，\u4e0d\u80fd\u518d\u5ba1\u6838\u5176\u4ed6\u7533\u8bf7")
        now = datetime.now().isoformat(timespec="seconds")
        note = "\u7ba1\u7406\u5458\u5141\u8bb8\u9886\u53d6" if decision == "approve" else "\u7ba1\u7406\u5458\u4e0d\u5141\u8bb8\u9886\u53d6"
        conn.execute(
            "UPDATE claims SET status=?, reviewed_at=?, review_note=? WHERE id=?",
            (target, now, note, claim_id),
        )
        if decision == "approve":
            conn.execute(
                """UPDATE claims SET status='rejected', reviewed_at=?, review_note=?
                   WHERE item_id=? AND id<>? AND status='pending'""",
                (now, "\u8be5\u7269\u54c1\u5df2\u5141\u8bb8\u5176\u4ed6\u7533\u8bf7\u8005\u9886\u53d6", item_id, claim_id),
            )
            conn.execute("UPDATE items SET status=? WHERE item_id=?", (loc.STATUS_DONE, item_id))
        else:
            _refresh_waiting_status(conn, item_id)
        return _review_result(conn, item_id, claim_id)


def return_collected_item(item_id: str) -> None:
    """Reopen the item and resolve its previous claim cycle together."""
    with get_conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        item = conn.execute("SELECT status FROM items WHERE item_id=?", (item_id,)).fetchone()
        if item is None:
            raise LookupError("\u7269\u54c1\u4e0d\u5b58\u5728")
        if item["status"] != loc.STATUS_DONE:
            raise ValueError("\u53ea\u6709\u5df2\u9886\u53d6\u7684\u7269\u54c1\u53ef\u4ee5\u8bef\u9886\u653e\u56de")

        now = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            """UPDATE claims SET status='returned', review_note=TRIM(review_note || ?)
               WHERE item_id=? AND status='approved'""",
            (f" \u8bef\u9886\u653e\u56de\u4e8e {now.replace('T', ' ')}", item_id),
        )
        conn.execute(
            """UPDATE claims SET status='rejected', reviewed_at=?, review_note=?
               WHERE item_id=? AND status='pending'""",
            (now, "\u7269\u54c1\u5df2\u653e\u56de\u7b49\u5f85\u9886\u53d6，\u8bf7\u91cd\u65b0\u7533\u8bf7", item_id),
        )
        conn.execute("UPDATE items SET status=? WHERE item_id=?", (loc.STATUS_PENDING, item_id))


# ---------------- \u7edf\u8ba1 ----------------

def get_stats() -> dict:
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) c FROM items").fetchone()["c"]
        by_status = {r["status"]: r["c"] for r in conn.execute(
            "SELECT status, COUNT(*) c FROM items GROUP BY status")}
        by_category = {r["category"]: r["c"] for r in conn.execute(
            "SELECT category, COUNT(*) c FROM items GROUP BY category ORDER BY c DESC LIMIT 8")}
        by_building = {r["building"]: r["c"] for r in conn.execute(
            "SELECT building, COUNT(*) c FROM items WHERE building!='' GROUP BY building ORDER BY c DESC LIMIT 10")}
    return {"total": total, "by_status": by_status,
            "by_category": by_category, "by_building": by_building}
