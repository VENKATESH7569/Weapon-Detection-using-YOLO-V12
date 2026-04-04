from flask import Blueprint, session, render_template, jsonify
from utils.helpers import login_required
from database import get_detections_by_user
import json

history_bp = Blueprint("history", __name__)


@history_bp.route("/history")
@login_required
def history():
    records = get_detections_by_user(session["user_id"])
    history_data = []
    for row in records:
        history_data.append({
            "id": row["id"],
            "filename": row["filename"],
            "source_type": row["source_type"],
            "detections": json.loads(row["detections_json"]),
            "total_detections": row["total_detections"],
            "created_at": row["created_at"]
        })
    return render_template("history.html", username=session["username"], history=history_data)


@history_bp.route("/history/api")
@login_required
def history_api():
    records = get_detections_by_user(session["user_id"])
    history_data = []
    for row in records:
        history_data.append({
            "id": row["id"],
            "filename": row["filename"],
            "source_type": row["source_type"],
            "detections": json.loads(row["detections_json"]),
            "total_detections": row["total_detections"],
            "created_at": row["created_at"]
        })
    return jsonify(history_data)