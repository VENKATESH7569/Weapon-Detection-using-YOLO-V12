from ultralytics import YOLO
import cv2
import numpy as np
import os
import uuid
import io
import json
from PIL import Image
from config import (
    UPLOAD_FOLDER, CONFIDENCE_THRESHOLD, IOU_THRESHOLD,
    CLASS_NAMES, COLORS
)
from utils.helpers import allowed_file
from database import save_detection
from services.gemini_helper import validate_detection


def run_inference(file, user_id, model):
    """
    Run weapon detection on an uploaded image file.

    Flow:
      1. YOLO inference on uploaded image
      2. Gemini validates / corrects the result
         - If not a weapon image → returns message, no save
         - If weapon found → saves annotated image, returns final result
      3. Returns JSON-serializable dict for the route handler.
    """
    if not allowed_file(file.filename):
        return {"error": "Invalid file type. Only JPG, JPEG, PNG allowed."}

    image_bytes = file.stream.read()
    file.stream.seek(0)

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img_array = np.array(img)
    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

    print("[DETECTOR] Running YOLO inference...")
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
    print(f"[DETECTOR] YOLO found {len(yolo_detections)} detection(s).")

    gemini_result = validate_detection(image_bytes, yolo_detections)

    if not gemini_result["is_weapon"]:
        return {
            "is_weapon": False,
            "detections": [],
            "total": 0,
            "message": gemini_result["message"]
        }

    final_detections = gemini_result["detections"]
    verified_by = gemini_result["source"]    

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

    filename = f"{uuid.uuid4().hex}.jpg"
    save_path = os.path.join(UPLOAD_FOLDER, filename)
    cv2.imwrite(save_path, annotated)

    save_detection(
        user_id=user_id,
        filename=filename,
        source_type="upload",
        detections_json=json.dumps(final_detections),
        total_detections=len(final_detections)
    )

    print(f"[DETECTOR] Result: {len(final_detections)} weapon(s)")
    return {
        "is_weapon": True,
        "filename": filename,
        "image_url": f"/static/uploads/{filename}",
        "detections": final_detections,
        "total": len(final_detections),
        "verified_by": verified_by,
        "message": ""
    }