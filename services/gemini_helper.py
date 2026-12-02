import google.generativeai as genai
import base64
import json
import io
from PIL import Image
from config import GEMINI_API_KEYS, GEMINI_MODEL, CLASS_NAMES

# ──────────────────────────────────────────────
# API Key Rotation State
# ──────────────────────────────────────────────
_current_key_index = 0


def _configure_client():
    """Configure Gemini with the current API key. Returns model or None if all exhausted."""
    global _current_key_index
    if _current_key_index >= len(GEMINI_API_KEYS):
        print("\n[ANALYSIS] No Gemini API key is available. Configure GEMINI_API_KEY or GEMINI_API_KEYS in the environment.\n")
        return None
    genai.configure(api_key=GEMINI_API_KEYS[_current_key_index])
    return genai.GenerativeModel(GEMINI_MODEL)


def _rotate_key():
    """Rotate to next available API key. Returns True if rotated, False if all exhausted."""
    global _current_key_index
    _current_key_index += 1
    if _current_key_index >= len(GEMINI_API_KEYS):
        print("\n[ANALYSIS] No Gemini API key is available. Configure GEMINI_API_KEY or GEMINI_API_KEYS in the environment.\n")
        return False
    print(f"[ANALYSIS] Rotating to API Key {_current_key_index + 1}/{len(GEMINI_API_KEYS)}")
    return True


def _call_gemini_with_image(prompt, image_bytes):
    """
    Send a prompt + image to Gemini with automatic key rotation on quota exhaustion.
    Returns the response text string, or None if all keys are exhausted.
    """
    global _current_key_index

    while _current_key_index < len(GEMINI_API_KEYS):
        try:
            model = _configure_client()
            if model is None:
                return None

            pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            response = model.generate_content([prompt, pil_image])
            return response.text

        except Exception as e:
            err_str = str(e).lower()
            is_quota_error = any(kw in err_str for kw in [
                "quota", "exhausted", "rate limit", "429",
                "resource_exhausted", "too many requests"
            ])

            if is_quota_error:
                print(f"[ANALYSIS] Key {_current_key_index + 1} hit quota. Rotating...")
                if not _rotate_key():
                    return None
                # Retry with next key
            else:
                print(f"[ANALYSIS] Error calling API: {e}")
                return None

    print("\n[ANALYSIS] No Gemini API key is available. Configure GEMINI_API_KEY or GEMINI_API_KEYS in the environment.\n")
    return None


def _parse_json_response(text):
    """Safely parse JSON from Gemini response (handles markdown code fences)."""
    if not text:
        return None
    clean = text.strip()
    # Strip markdown code fence if present
    if "```" in clean:
        parts = clean.split("```")
        for part in parts[1:]:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            try:
                return json.loads(part)
            except Exception:
                continue
    try:
        return json.loads(clean)
    except Exception:
        return None


# ──────────────────────────────────────────────
# Main Public Function
# ──────────────────────────────────────────────

def validate_detection(image_bytes, yolo_detections):
    """
    Validates YOLO weapon detections using Gemini AI.

    Two-step process:
      Step 1 — Is this image even a weapon?
               (Catches false positives: phones, remotes, keyboards, etc.)
      Step 2 — If weapon, verify YOLO output. Correct if wrong or missed.

    Args:
        image_bytes  : Raw bytes of the image (JPEG/PNG)
        yolo_detections : List of dicts [{class, confidence, bbox}, ...]

    Returns:
        {
            "is_weapon" : bool,
            "detections": [...],          # final corrected detections
            "source"    : "yolo"|"gemini"|"none",
            "message"   : str             # non-empty only for non-weapon images
        }
    """

    # ── Step 1: Is this image a weapon? ──────────────────────
    weapon_check_prompt = (
        "You are a security AI. Carefully look at this image.\n\n"
        "Your ONLY task: determine if this image contains any weapon from these classes: "
        "gun, knife, rifle, shotgun.\n\n"
        "Objects like mobile phones, keyboards, TV remotes, food items, household objects, "
        "tools (not weapons), toy guns (clearly toys), etc. are NOT weapons.\n\n"
        "Respond in this EXACT JSON format only — no other text:\n"
        "{\n"
        '  "is_weapon": true or false,\n'
        '  "reason": "one-line reason"\n'
        "}"
    )

    print("[ANALYSIS] Step 1: Checking if image contains a weapon...")
    response1 = _call_gemini_with_image(weapon_check_prompt, image_bytes)

    if response1 is None:
        # Gemini completely unavailable — fall back to YOLO result as-is
        print("[ANALYSIS] Unavailable. Falling back to YOLO result.")
        if yolo_detections:
            return {"is_weapon": True, "detections": yolo_detections, "source": "yolo", "message": ""}
        return {"is_weapon": False, "detections": [], "source": "none",
                "message": "No weapons detected."}

    parsed1 = _parse_json_response(response1)
    if parsed1 is None:
        print(f"[ANALYSIS] Could not parse Step 1 response: {response1}")
        # Fall back: trust YOLO if it found something
        is_weapon = bool(yolo_detections)
    else:
        is_weapon = bool(parsed1.get("is_weapon", False))
        print(f"[ANALYSIS] Step 1 result -> is_weapon={is_weapon} | reason: {parsed1.get('reason','')}")

    # ── Not a weapon: return early ────────────────────────────
    if not is_weapon:
        return {
            "is_weapon": False,
            "detections": [],
            "source": "model",
            "message": (
                "No weapon detected. "
                "The image does not appear to contain a weapon."
            )
        }

    # ── Step 2: Validate / Correct YOLO detections ───────────
    if yolo_detections:
        yolo_summary = ", ".join(
            f"{d['class']} ({d['confidence'] * 100:.0f}% confidence)"
            for d in yolo_detections
        )
    else:
        yolo_summary = "YOLO found NO weapons (zero detections)."

    valid_classes = ", ".join(CLASS_NAMES)
    correction_prompt = (
        "You are a security AI validating weapon detection results.\n\n"
        f"YOLO model output on this image: {yolo_summary}\n\n"
        f"Valid weapon classes: {valid_classes}\n\n"
        "Your task:\n"
        "1. Carefully examine the image.\n"
        "2. Identify ALL weapons present.\n"
        "3. If YOLO is correct → confirm it.\n"
        "4. If YOLO is wrong (wrong class) or missed weapons → provide the correct output.\n"
        "5. Use ONLY these classes: gun, knife, rifle, shotgun.\n"
        "6. Confidence should reflect how certain you are (0.0 to 1.0).\n\n"
        "Respond in this EXACT JSON format only — no other text:\n"
        "{\n"
        '  "yolo_was_correct": true or false,\n'
        '  "detections": [\n'
        '    {"class": "knife", "confidence": 0.92},\n'
        "    ...\n"
        "  ],\n"
        '  "explanation": "brief explanation of what you see"\n'
        "}"
    )

    print("[ANALYSIS] Step 2: Validating YOLO detections...")
    response2 = _call_gemini_with_image(correction_prompt, image_bytes)

    if response2 is None:
        # Gemini unavailable — fall back to YOLO if it found anything
        print("[ANALYSIS] Unavailable for correction step. Using YOLO result.")
        return {
            "is_weapon": True,
            "detections": yolo_detections,
            "source": "yolo",
            "message": ""
        }

    parsed2 = _parse_json_response(response2)
    if parsed2 is None:
        print(f"[ANALYSIS] Could not parse Step 2 response: {response2}")
        return {"is_weapon": True, "detections": yolo_detections, "source": "yolo", "message": ""}

    yolo_was_correct = bool(parsed2.get("yolo_was_correct", False))
    explanation = parsed2.get("explanation", "")
    gemini_raw_dets = parsed2.get("detections", [])
    print(f"[ANALYSIS] Step 2 -> yolo_correct={yolo_was_correct} | {explanation}")

    # If YOLO was correct AND it had detections → keep YOLO output (has bbox coordinates)
    if yolo_was_correct and yolo_detections:
        print("[ANALYSIS] YOLO output confirmed. Using YOLO detections (with bboxes).")
        return {"is_weapon": True, "detections": yolo_detections, "source": "yolo", "message": ""}

    # YOLO was wrong or empty — use Gemini's corrected detections
    final_detections = []
    for det in gemini_raw_dets:
        cls = det.get("class", "").lower().strip()
        if cls in CLASS_NAMES:
            final_detections.append({
                "class": cls,
                "confidence": round(float(det.get("confidence", 0.85)), 2),
                "bbox": [0, 0, 0, 0],   # No bbox from Gemini; flagged for frontend
                "source": "model"
            })

    if not final_detections:
        # Gemini said weapon but gave no valid classes — graceful fallback
        print("[ANALYSIS] System returned no valid detections despite weapon=True.")
        return {"is_weapon": True, "detections": yolo_detections, "source": "yolo", "message": ""}

    print(f"[ANALYSIS] Corrected to: {[d['class'] for d in final_detections]}")
    return {"is_weapon": True, "detections": final_detections, "source": "model", "message": ""}
