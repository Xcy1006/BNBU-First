# -*- coding: utf-8 -*-
"""BNBU-First \u5931\u7269\u62db\u9886\u7cfb\u7edf —— FastAPI \u4e3b\u5e94\u7528。

\u542f\u52a8（\u5728\u9879\u76ee\u6839\u76ee\u5f55 BNBU-First/ \u4e0b\u6267\u884c）：
    python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
\u6216\u76f4\u63a5\u8fd0\u884c startup_scripts/start.sh
"""
import logging
import os
import uuid
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from . import config, database as db, locations as loc, model_service, photo_search

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
log = logging.getLogger("app")

app = FastAPI(title="BNBU-First \u5931\u7269\u62db\u9886\u7cfb\u7edf API", version="1.0.0")
db.init_db()

# ------------------------------------------------------------------
# \u524d\u7aef\u9759\u6001\u8d44\u6e90 & \u4e0a\u4f20\u7167\u7247
# ------------------------------------------------------------------
app.mount("/assets", StaticFiles(directory=os.path.join(config.FRONTEND_DIR, "assets")), name="assets")
app.mount("/css", StaticFiles(directory=os.path.join(config.FRONTEND_DIR, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(config.FRONTEND_DIR, "js")), name="js")


@app.get("/")
def index():
    return FileResponse(os.path.join(config.FRONTEND_DIR, "index.html"))


def _to_preview_url(rel_path: str) -> str:
    """\u628a\u76f8\u5bf9\u8def\u5f84 'item_001/front.jpg' \u8f6c\u6210\u7f51\u9875\u53ef\u8bbf\u95ee\u7684 '/uploads/item_001/front.jpg'"""
    return f"/uploads/{rel_path.lstrip('/')}" if rel_path else ""


# \u4e0a\u4f20\u76ee\u5f55\u6302\u8f7d（\u653e\u5728\u51fd\u6570\u5b9a\u4e49\u540e\u907f\u514d\u906e\u853d /api \u524d\u7f00，\u8def\u5f84\u72ec\u7acb\u65e0\u51b2\u7a81）
os.makedirs(config.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=config.UPLOAD_DIR), name="uploads")


# ------------------------------------------------------------------
# \u5c0f\u7ec4\u7ea6\u5b9a\u7684\u4e09\u4e2a\u6838\u5fc3\u63a5\u53e3
# ------------------------------------------------------------------

@app.post("/api/items")
async def create_item(
    photos: list[UploadFile] = File(..., description="\u7269\u54c1\u7167\u7247，\u53ef\u591a\u5f20（\u81f3\u5c11 1 \u5f20）"),
    title: str = Form(..., description="\u7269\u54c1\u540d\u79f0"),
    description: str = Form("", description="\u7269\u54c1\u63cf\u8ff0"),
    category: str = Form("", description="\u7c7b\u522b（\u7559\u7a7a\u5219\u7528 YOLO \u81ea\u52a8\u8bc6\u522b）"),
    building: str = Form("", description="\u697c\u680b\u4ee3\u7801，\u5982 T8"),
    room: str = Form("", description="\u623f\u95f4\u53f7，\u5982 405"),
    storage_location: str = Form("", description="\u9886\u53d6\u5730\u70b9（\u5b8c\u6574\u5c55\u793a\u4e32）"),
    map_x: float = Form(None, description="\u5730\u56fe\u6807\u8bb0 x（0~1 \u6bd4\u4f8b\u5750\u6807）"),
    map_y: float = Form(None, description="\u5730\u56fe\u6807\u8bb0 y（0~1 \u6bd4\u4f8b\u5750\u6807）"),
    contact: str = Form("", description="\u8054\u7cfb\u65b9\u5f0f"),
):
    """\u53d1\u5e03\u5931\u7269\u62db\u9886：\u5b58\u7167\u7247 → \u5199\u5e93 → \u8c03\u6a21\u578b\u5165\u5e93。\u8fd4\u56de item_id。"""
    if not photos:
        raise HTTPException(400, "\u8bf7\u81f3\u5c11\u4e0a\u4f20\u4e00\u5f20\u7167\u7247")
    if (map_x is None) != (map_y is None) or (
        map_x is not None and map_y is not None and not (0 <= map_x <= 1 and 0 <= map_y <= 1)
    ):
        raise HTTPException(422, "\u5730\u56fe\u5750\u6807\u9700\u8981\u6210\u5bf9\u63d0\u4f9b，\u4e14\u8303\u56f4\u4e3a 0 \u5230 1。")

    item_id = db.next_item_id()
    item_dir = os.path.join(config.UPLOAD_DIR, item_id)
    os.makedirs(item_dir, exist_ok=True)

    rel_paths, written = [], []
    try:
        for f in photos:
            ext = os.path.splitext(f.filename or "")[1].lower() or ".jpg"
            if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"):
                ext = ".jpg"
            fname = f"photo_{uuid.uuid4().hex[:8]}{ext}"
            dest = Path(item_dir) / fname
            save_image(f, dest, written)
            rel_paths.append(f"{item_id}/{fname}")
    except HTTPException:
        for path in written:
            path.unlink(missing_ok=True)
        raise
    except OSError as e:
        for path in written:
            path.unlink(missing_ok=True)
        raise HTTPException(500, f"\u7167\u7247\u4fdd\u5b58\u5931\u8d25: {e}")

    # \u4fdd\u7559\u53d1\u5e03\u8868\u5355\u7684\u7c7b\u522b\u9009\u62e9\u89c4\u5219。
    if not category:
        try:
            category = model_service.detect_category(
                os.path.join(config.UPLOAD_DIR, rel_paths[0])) or "\u5176\u4ed6"
        except Exception:  # noqa: BLE001
            category = "\u5176\u4ed6"

    display = storage_location or loc.location_display(building, room)
    data = {
        "item_id": item_id, "title": title, "description": description,
        "category": category, "building": building, "room": room,
        "storage_location": display, "map_x": map_x, "map_y": map_y,
        "contact": contact, "status": loc.STATUS_PENDING,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    db.insert_item(data, rel_paths)

    # \u8c03\u7528\u6a21\u578b\u5165\u5e93（Chinese-CLIP \u5411\u91cf\u5316）。\u5931\u8d25\u4e0d\u963b\u585e\u53d1\u5e03，\u4ec5\u8bb0\u5f55\u65e5\u5fd7。
    indexed = 0
    try:
        ret = await run_in_threadpool(model_service.index_item, item_id)
        indexed = ret["indexed_photos"]
    except Exception as e:  # noqa: BLE001
        log.warning("\u6a21\u578b\u5165\u5e93\u5931\u8d25（\u7269\u54c1\u5df2\u4fdd\u5b58，\u53ef\u7a0d\u540e\u91cd\u5efa\u7d22\u5f15）: %s", e)

    log.info("\u53d1\u5e03\u6210\u529f %s《%s》%d\u5f20\u7167\u7247，\u7d22\u5f15%d\u5f20", item_id, title, len(rel_paths), indexed)
    return JSONResponse({
        "item_id": item_id,
        "title": title,
        "category": category,
        "storage_location": display,
        "photos": rel_paths,
        "indexed_photos": indexed,
        "model_backend": "yolov8_chinese_clip",
    })


def save_image(photo: UploadFile, destination: Path, written: list[Path] | None = None) -> None:
    data = photo.file.read(config.MAX_PHOTO_BYTES + 1)
    if len(data) > config.MAX_PHOTO_BYTES:
        raise HTTPException(413, "\u7167\u7247\u8d85\u8fc7\u5927\u5c0f\u9650\u5236。")
    if written is not None:
        written.append(destination)
    destination.write_bytes(data)
    try:
        photo_search.check_image(destination)
    except ValueError as error:
        raise HTTPException(415, str(error)) from error


def search_uploaded_photo(photo: UploadFile, topk: int) -> list[dict]:
    with TemporaryDirectory(prefix="bnbu_query_") as folder:
        path = Path(folder) / "query.jpg"
        save_image(photo, path)
        return model_service.search_photo(path, topk)


@app.post("/api/search")
async def search_items(
    text: str = Form(None, description="\u4e2d\u6587\u63cf\u8ff0\u641c\u7d22（\u4e0e photo \u4e8c\u9009\u4e00）"),
    photo: UploadFile = File(None, description="\u67e5\u8be2\u7167\u7247（\u4e0e text \u4e8c\u9009\u4e00）"),
    topk: int = Form(config.SEARCH_TOPK),
):
    """\u76f8\u4f3c\u7269\u54c1\u641c\u7d22：\u8fd4\u56de\u5b8c\u6574\u5019\u9009\u6392\u5e8f，\u6bcf\u6761\u542b item_id/preview_url/storage_location。"""
    text = (text or "").strip()
    if bool(text) == (photo is not None):
        raise HTTPException(400, "\u8bf7\u63d0\u4f9b\u4e2d\u6587\u63cf\u8ff0 text \u6216\u67e5\u8be2\u7167\u7247 photo（\u4e8c\u9009\u4e00）")

    limit = max(1, min(topk, 50))
    if photo is None:
        results = model_service.search_text(text, limit)
        backend = "keyword"
    else:
        try:
            results = await run_in_threadpool(search_uploaded_photo, photo, limit)
        except HTTPException:
            raise
        except Exception as error:
            log.exception("Photo search failed")
            raise HTTPException(503, "\u7167\u7247\u68c0\u7d22\u6682\u4e0d\u53ef\u7528，\u8bf7\u68c0\u67e5\u672c\u5730\u6a21\u578b\u548c\u8fd0\u884c\u73af\u5883。") from error
        backend = "yolov8_chinese_clip"

    # \u7528 item_id \u56de\u67e5\u7269\u54c1\u4fe1\u606f，\u628a image \u6362\u6210 preview_url
    candidates, seen = [], set()
    for r in results:
        if r["item_id"] in seen:      # \u540c\u4e00\u7269\u54c1\u53ea\u51fa\u73b0\u4e00\u6b21（\u53d6\u6700\u9ad8\u5206\u90a3\u6b21）
            continue
        seen.add(r["item_id"])
        item = db.get_item(r["item_id"])
        if not item:
            continue
        candidates.append({
            "item_id": item["item_id"],
            "score": r["score"],
            "preview_url": _to_preview_url(r["image"] or (item["photos"][0] if item["photos"] else "")),
            "title": item["title"],
            "description": item["description"],
            "category": item["category"],
            "storage_location": item["storage_location"],
            "status": item["status"],
            "created_at": item["created_at"],
        })
    return JSONResponse({"query": text or "（\u56fe\u7247\u641c\u7d22）", "count": len(candidates),
                         "model_backend": backend,
                         "candidates": candidates})


def _item_detail_payload(item_id: str, *, include_claims: bool = False) -> dict:
    item = db.get_item(item_id)
    if not item:
        raise HTTPException(404, f"\u7269\u54c1 {item_id} \u4e0d\u5b58\u5728")
    photos = item.pop("photos", [])
    item["photo_urls"] = [_to_preview_url(p) for p in photos]
    item["cover_url"] = item["photo_urls"][0] if item["photo_urls"] else ""
    claims = db.get_claims(item_id)
    item["claim_count"] = len(claims)
    item["pending_claim_count"] = sum(c["status"] == "pending" for c in claims)
    if include_claims:
        item["claims"] = claims
    return item


@app.get("/api/items/{item_id}")
def get_item_detail(item_id: str):
    """Public detail omits applicants' names and contact information."""
    return JSONResponse(_item_detail_payload(item_id))


@app.get("/api/admin/items")
def list_review_items(limit: int = 200):
    """Local demonstration admin view; account authentication is not configured."""
    items = db.list_items(status=loc.STATUS_CLAIMED, limit=max(1, min(limit, 200)))
    for item in items:
        item["cover_url"] = _to_preview_url(item.pop("cover") or "")
        item["pending_claim_count"] = sum(
            c["status"] == "pending" for c in db.get_claims(item["item_id"])
        )
    return JSONResponse({"count": len(items), "items": items})


@app.get("/api/admin/items/{item_id}")
def get_review_item(item_id: str):
    return JSONResponse(_item_detail_payload(item_id, include_claims=True))


@app.post("/api/admin/items/{item_id}/claims/{claim_id}/review")
def review_claim(item_id: str, claim_id: int, decision: str = Form(...)):
    if decision not in ("approve", "reject"):
        raise HTTPException(400, "\u8bf7\u9009\u62e9\u5141\u8bb8\u9886\u53d6\u6216\u4e0d\u5141\u8bb8")
    try:
        result = db.review_claim(item_id, claim_id, decision)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    if decision == "approve":
        message = "\u5df2\u5141\u8bb8\u9886\u53d6，\u7269\u54c1\u5df2\u52a0\u5165\u6210\u529f\u627e\u56de"
    elif result["pending_claim_count"]:
        message = "\u5df2\u62d2\u7edd\u8be5\u7533\u8bf7，\u4ecd\u6709\u5176\u4ed6\u7533\u8bf7\u5f85\u5ba1\u6838"
    else:
        message = "\u5df2\u62d2\u7edd\u8be5\u7533\u8bf7，\u7269\u54c1\u5df2\u6062\u590d\u4e3a\u7b49\u5f85\u8ba4\u9886"
    return JSONResponse({"ok": True, **result, "message": message})


@app.post("/api/admin/items/{item_id}/return")
def return_collected_item(item_id: str):
    try:
        db.return_collected_item(item_id)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    return JSONResponse({"ok": True, "item_id": item_id, "status": loc.STATUS_PENDING,
                         "message": "\u7269\u54c1\u5df2\u653e\u56de\u7b49\u5f85\u9886\u53d6\u5217\u8868"})


# ------------------------------------------------------------------
# \u6269\u5c55\u63a5\u53e3
# ------------------------------------------------------------------

@app.get("/api/items")
def list_items(status: str = None, category: str = None, building: str = None,
               q: str = None, limit: int = 60, active_only: bool = False, presentation: bool = False):
    items = db.list_items(status=status, category=category, building=building,
                          q=q, limit=max(1, min(limit, 200)), active_only=active_only)
    if presentation:
        items = model_service.home_presentation(items)
    for it in items:
        it["cover_url"] = _to_preview_url(it.pop("cover") or "")
    return JSONResponse({"count": len(items), "items": items})


def _claim_key_hash(claim_key: str) -> str | None:
    if not claim_key:
        return None
    try:
        value = bytes.fromhex(claim_key)
        if len(claim_key) != 64 or len(value) != 32:
            raise ValueError
    except ValueError as error:
        raise HTTPException(400, "\u7533\u8bf7\u51ed\u8bc1\u683c\u5f0f\u65e0\u6548，\u8bf7\u5237\u65b0\u9875\u9762\u540e\u91cd\u8bd5") from error
    return sha256(value).hexdigest()


@app.post("/api/items/{item_id}/claim")
def claim_item(item_id: str, claimant: str = Form(...), contact: str = Form(...),
               message: str = Form(""), claim_key: str = Form("")):
    claimant, contact, message = claimant.strip(), contact.strip(), message.strip()
    if not claimant or not contact:
        raise HTTPException(400, "\u8bf7\u586b\u5199\u59d3\u540d\u548c\u8054\u7cfb\u65b9\u5f0f")
    if len(claimant) > 100 or len(contact) > 200 or len(message) > 2000:
        raise HTTPException(400, "\u59d3\u540d、\u8054\u7cfb\u65b9\u5f0f\u6216\u8865\u5145\u8bf4\u660e\u8fc7\u957f")
    try:
        claim_id = db.add_claim(item_id, claimant, contact, message, claim_key_hash=_claim_key_hash(claim_key))
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    return JSONResponse({"ok": True, "item_id": item_id, "claim_id": claim_id,
                         "status": loc.STATUS_CLAIMED,
                         "message": "\u7533\u8bf7\u5df2\u63d0\u4ea4，\u7b49\u5f85\u7ba1\u7406\u5458\u5ba1\u6838"})


@app.post("/api/items/{item_id}/claim/cancel")
def cancel_claim(item_id: str, claim_key: str = Form(""), claimant: str = Form(""), contact: str = Form("")):
    claimant, contact = claimant.strip(), contact.strip()
    if bool(claimant) != bool(contact):
        raise HTTPException(400, "\u8bf7\u8f93\u5165\u539f\u7533\u8bf7\u7684\u59d3\u540d\u548c\u8054\u7cfb\u65b9\u5f0f")
    try:
        status = db.cancel_claim(item_id, claim_key_hash=_claim_key_hash(claim_key), claimant=claimant, contact=contact)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    return JSONResponse({"ok": True, "item_id": item_id, "status": status, "message": "\u5df2\u53d6\u6d88\u9886\u53d6\u7533\u8bf7"})


@app.post("/api/items/{item_id}/collected")
def mark_collected(item_id: str, claim_id: int = Form(...)):
    """Compatibility alias: completion must refer to a specific approved claim."""
    return review_claim(item_id, claim_id, "approve")


@app.get("/api/locations")
def get_locations():
    """\u628a\u6821\u56ed\u5730\u70b9/\u6559\u5b66\u697c\u697c\u5c42\u914d\u7f6e\u4e0b\u53d1\u7ed9\u524d\u7aef。"""
    return JSONResponse({
        "locations": loc.LOCATIONS,
        "teaching_buildings": loc.TEACHING_BUILDINGS,
        "floors": loc.TEACHING_FLOORS,
        "rooms_per_floor": loc.CLASSROOMS_PER_FLOOR,
        "room_codes": loc.FLOOR_ROOMS,
        "categories": loc.CATEGORIES,
        "map_size": {"w": 5600, "h": 4000},
    })


@app.get("/api/stats")
def stats():
    return JSONResponse(db.get_stats())


@app.get("/api/health")
def health():
    return JSONResponse({"ok": True, "model_backend": "keyword + yolov8_chinese_clip",
                         "application": "bnbu-first-demo", "data_mode": "project",
                         "installation_id": config.INSTALLATION_ID,
                         "text_search": "keyword", "photo_search": "yolov8_chinese_clip",
                         "detector": config.PHOTO_WEIGHTS.name,
                         "model_files_ready": photo_search.model_files_ready(),
                         "time": datetime.now().isoformat(timespec="seconds")})
