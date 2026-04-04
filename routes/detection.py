from flask import Blueprint, request, session, redirect, url_for, render_template, jsonify, current_app
from utils.helpers import login_required
from services.detector import run_inference
from services.webcam import analyze_snapshot
from database import get_detection_stats
import base64

detection_bp = Blueprint("detection", __name__)


@detection_bp.route("/dashboard")
@login_required
def dashboard():
    stats = get_detection_stats(session["user_id"])
    return render_template("dashboard.html", username=session["username"], stats=stats)


@detection_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        if "image" not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files["image"]
        if file.filename == "":
            return jsonify({"error": "No file selected"}), 400

        result = run_inference(file, session["user_id"], current_app.yolo_model)
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result), 200

    return render_template("upload.html", username=session["username"])


@detection_bp.route("/realtime")
@login_required
def realtime():
    return render_template("realtime.html", username=session["username"])


@detection_bp.route("/capture", methods=["POST"])
@login_required
def capture():
    """Receives a base64-encoded webcam snapshot, runs YOLO + Gemini, returns JSON result."""
    data = request.get_json()
    if not data or "image" not in data:
        return jsonify({"error": "No image data provided"}), 400

    try:
        image_data = data["image"]
        # Strip data URL prefix if present (e.g. "data:image/jpeg;base64,...")
        if "," in image_data:
            image_data = image_data.split(",")[1]
        image_bytes = base64.b64decode(image_data)
    except Exception as e:
        return jsonify({"error": f"Invalid image data: {str(e)}"}), 400

    result = analyze_snapshot(image_bytes, session["user_id"], current_app.yolo_model)
    return jsonify(result), 200