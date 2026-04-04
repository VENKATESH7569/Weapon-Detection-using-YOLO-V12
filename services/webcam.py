import cv2
import numpy as np
import io
import uuid
import json
import os
from PIL import Image
from config import (
    CONFIDENCE_THRESHOLD, IOU_THRESHOLD,
    CLASS_NAMES, COLORS, UPLOAD_FOLDER
)
from database import save_detection
from services.gemini_helper import validate_detection


def analyze_snapshot(image_bytes, user_id, model):
    """
    Analyze a single captured frame from the webcam.

    This replaces the old continuous MJPEG streaming approach.
    The browser captures a frame, sends it here as raw bytes,
    and we run YOLO + Gemini validation exactly like the upload flow.

    Returns JSON-serializable dict for the /capture route.
    """
    # ── Decode image ─────────────────────────────────────────
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img_array = np.array(img)
    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

    # ── YOLO Inference ───────────────────────────────────────
    print("[WEBCAM] Running YOLO on captured snapshot...")
    results = model.predict(
        source=img_bgr,
        conf=CONFIDENCE_THRESHOLD,
        iou=IOU_THRESHOLD,
        verbose=False
    )[0]

    yolo_detections = []
    for box in results.boxes:
        cls = int(box.cls[0])
        conf = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        label = CLASS_NAMES[cls]
        yolo_detections.append({
            "class": label,
            "confidence": round(conf, 2),
            "bbox": [x1, y1, x2, y2]
        })
    print(f"[WEBCAM] YOLO found {len(yolo_detections)} detection(s).")

    # ── Gemini Validation ────────────────────────────────────
    gemini_result = validate_detection(image_bytes, yolo_detections)

    # ── Not a weapon image ───────────────────────────────────
    if not gemini_result["is_weapon"]:
        return {
            "is_weapon": False,
            "detections": [],
            "total": 0,
            "message": gemini_result["message"]
        }

    final_detections = gemini_result["detections"]
    verified_by = gemini_result["source"]

    # ── Draw Annotations ─────────────────────────────────────
    annotated = img_bgr.copy()

    if verified_by == "yolo" and yolo_detections:
        for det in yolo_detections:
            x1, y1, x2, y2 = det["bbox"]
            label = det["class"]
            conf = det["confidence"]
            color = COLORS.get(label, (33, 150, 243))
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            (tw, th), _ = cv2.getTextSize(
                f"{label} {conf:.2f}", cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
            )
            cv2.rectangle(annotated, (x1, y1 - th - 10), (x1 + tw + 6, y1), color, -1)
            cv2.putText(annotated, f"{label} {conf:.2f}", (x1 + 3, y1 - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    elif final_detections:
        h, w = annotated.shape[:2]
        cv2.rectangle(annotated, (0, 0), (w, 48), (33, 150, 243), -1)
        classes_str = " | ".join(
            f"{d['class'].upper()} {d['confidence'] * 100:.0f}%"
            for d in final_detections
        )
        cv2.putText(annotated, f"AI Verified: {classes_str}",
                    (10, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    # ── Save annotated image ─────────────────────────────────
    filename = f"{uuid.uuid4().hex}.jpg"
    save_path = os.path.join(UPLOAD_FOLDER, filename)
    cv2.imwrite(save_path, annotated)

    # ── Save to DB ───────────────────────────────────────────
    save_detection(
        user_id=user_id,
        filename=filename,
        source_type="webcam",
        detections_json=json.dumps(final_detections),
        total_detections=len(final_detections)
    )

    print(f"[WEBCAM] Result: {len(final_detections)} weapon(s)")
    return {
        "is_weapon": True,
        "filename": filename,
        "image_url": f"/static/uploads/{filename}",
        "detections": final_detections,
        "total": len(final_detections),
        "verified_by": verified_by,
        "message": ""
    }