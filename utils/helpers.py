import os
import uuid
from functools import wraps
from flask import session, redirect, url_for
from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS


def login_required(f):
    """Shared login guard decorator for all protected routes."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_filename(extension="jpg"):
    return f"{uuid.uuid4().hex}.{extension}"


def get_upload_path(filename):
    return os.path.join(UPLOAD_FOLDER, filename)


def get_upload_url(filename):
    return f"/static/uploads/{filename}"


def ensure_upload_folder():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def format_detections_summary(detections):
    summary = {}
    for det in detections:
        label = det["class"]
        summary[label] = summary.get(label, 0) + 1
    return summary


def format_confidence(confidence):
    return f"{confidence * 100:.1f}%"