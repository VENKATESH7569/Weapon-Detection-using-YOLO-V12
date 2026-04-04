from flask import Flask, render_template
from config import SECRET_KEY, UPLOAD_FOLDER, MAX_CONTENT_LENGTH, MODEL_PATH
from database import init_db
from routes.auth import auth_bp
from routes.detection import detection_bp
from routes.history import history_bp
from utils.helpers import ensure_upload_folder
from ultralytics import YOLO
import os
import shutil

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

app.register_blueprint(auth_bp)
app.register_blueprint(detection_bp)
app.register_blueprint(history_bp)


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    # ── Prepare folders ──────────────────────────────────────
    ensure_upload_folder()
    init_db()

    # ── Copy siren to static if missing ─────────────────────
    siren_src = os.path.join(os.path.dirname(__file__), "siren.mp3")
    siren_dst = os.path.join(os.path.dirname(__file__), "static", "siren.mp3")
    if os.path.exists(siren_src) and not os.path.exists(siren_dst):
        shutil.copy2(siren_src, siren_dst)
        print("[APP] siren.mp3 copied to static/")
    elif not os.path.exists(siren_src) and not os.path.exists(siren_dst):
        print("[APP] siren.mp3 not found. Siren alert will be silent.")

    # ── Load YOLO model ONCE at startup ─────────────────────
    print("[APP] Loading YOLO model (this happens only once)...")
    app.yolo_model = YOLO(MODEL_PATH)
    print("[APP] YOLO model loaded successfully. Starting server...")

    app.run(debug=True, host="0.0.0.0", port=5000)