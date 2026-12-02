import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "model", "best.pt")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.45
MAX_CONTENT_LENGTH = 16 * 1024 * 1024

SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

CLASS_NAMES = ["gun", "knife", "rifle", "shotgun"]
COLORS = {
    "gun": (33, 150, 243),
    "knife": (76, 175, 80),
    "rifle": (255, 87, 34),
    "shotgun": (156, 39, 176)
}

GEMINI_API_KEYS = [
    key.strip()
    for key in os.environ.get("GEMINI_API_KEYS", os.environ.get("GEMINI_API_KEY", "")).split(",")
    if key.strip()
]

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
