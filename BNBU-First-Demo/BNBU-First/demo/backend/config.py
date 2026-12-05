# -*- coding: utf-8 -*-
"""\u5168\u5c40\u914d\u7f6e。\u53ef\u901a\u8fc7\u73af\u5883\u53d8\u91cf\u8986\u76d6。"""
import os
from hashlib import sha256
from pathlib import Path

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
INSTALLATION_ID = sha256(os.path.normcase(os.path.realpath(PROJECT_ROOT)).encode("utf-8")).hexdigest()

# Existing copies can still use their legacy database and uploads directory.
data_dir = Path(PROJECT_ROOT) / "demo_data"
legacy_db = Path(BASE_DIR) / "lostfound.db"
if not (data_dir / "lostfound.db").is_file() and legacy_db.is_file():
    DB_PATH = str(legacy_db)
    UPLOAD_DIR = str(Path(PROJECT_ROOT) / "uploads")
else:
    DB_PATH = str(data_dir / "lostfound.db")
    UPLOAD_DIR = str(data_dir / "uploads")
# \u524d\u7aef\u9759\u6001\u76ee\u5f55
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")

RETRIEVAL_DIR = Path(os.getenv(
    "BNBU_RETRIEVAL_DIR", Path(PROJECT_ROOT) / "retrieval",
)).resolve()
PHOTO_WEIGHTS = Path(os.getenv(
    "BNBU_YOLO_WEIGHTS", RETRIEVAL_DIR / "models" / "yolov8s_lost_found.pt",
)).resolve()
PHOTO_DEVICE = os.getenv("BNBU_MODEL_DEVICE", "auto")

# \u641c\u7d22\u8fd4\u56de\u5019\u9009\u6570\u91cf\u4e0a\u9650（“\u67e5\u770b\u66f4\u591a”\u5c55\u5f00\u540e\u6700\u591a\u663e\u793a\u591a\u5c11\u6761）
SEARCH_TOPK = int(os.environ.get("SEARCH_TOPK", "20"))
# \u6587\u5b57\u5173\u952e\u8bcd\u5206\u6570\u4f4e\u4e8e\u8be5\u9608\u503c\u7684\u5019\u9009\u4f1a\u88ab\u8fc7\u6ee4\u6389
SCORE_THRESHOLD = float(os.environ.get("SCORE_THRESHOLD", "0.05"))

# \u5355\u5f20\u7167\u7247\u5927\u5c0f\u4e0a\u9650（\u5b57\u8282），\u9ed8\u8ba4 10MB
MAX_PHOTO_BYTES = int(os.environ.get("MAX_PHOTO_BYTES", str(10 * 1024 * 1024)))
