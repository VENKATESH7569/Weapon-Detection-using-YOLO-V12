import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "model", "best.pt")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.45
MAX_CONTENT_LENGTH = 16 * 1024 * 1024

SECRET_KEY = "weapon_detection_secret_key_2024"

CLASS_NAMES = ["gun", "knife", "rifle", "shotgun"]
COLORS = {
    "gun": (33, 150, 243),
    "knife": (76, 175, 80),
    "rifle": (255, 87, 34),
    "shotgun": (156, 39, 176)
}

GEMINI_API_KEYS = [
    "AIzaSyAk5pDrn-SlxcUY26kB_ggjDD-54swvHx4",  # API Key 1
    "AIzaSyB_5nDQInbjxZB6CJ01FvBTYUlM_4ahUOw",  # API Key 2 — replace with different key # after changing the api key kindly press ctrl + s
    "AIzaSyB_5nDQInbjxZB6CJ01FvBTYUlM_4ahUOw",  # API Key 3 — replace with different key
    "AIzaSyB_5nDQInbjxZB6CJ01FvBTYUlM_4ahUOw",  # API Key 4 — replace with different key
    "AIzaSyB_5nDQInbjxZB6CJ01FvBTYUlM_4ahUOw",  # API Key 5 — replace with different key
]

GEMINI_MODEL = "gemini-2.5-flash"
