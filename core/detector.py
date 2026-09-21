"""
Toll Plaza Traffic Violation & E-Challan Enforcement System
AI Inference Engine: YOLOv5/YOLOv8 Detection, Triple-Riding Logic, ANPR / EasyOCR
"""

import os
import re
import sys
import time
import datetime
import threading
from pathlib import Path
import cv2
import numpy as np

# Force UTF-8 stdout on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from core.config import config
from core.database import record_violation
from core.mailer import send_violation_email

# Lazy singletons
_model = None
_ocr_reader = None
_model_lock = threading.Lock()

def get_yolo_model():
    """
    Loads YOLO detection model. Supports both custom YOLOv5 AutoShape models and YOLOv8 models.
    """
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                print(f"🤖 Loading model from {config.MODEL_PATH}...")
                model_loaded = False

                # 1. Try YOLOv5 via torch.hub (Matches user's best.pt)
                try:
                    import torch
                    m = torch.hub.load('ultralytics/yolov5', 'custom', path=config.MODEL_PATH, trust_repo=True, device='cpu')
                    m.conf = config.CONFIDENCE_THRESHOLD
                    _model = m
                    model_loaded = True
                    print(f"✅ YOLOv5 model loaded successfully. Classes: {m.names}")
                except Exception as e5:
                    print(f"Notice: torch.hub YOLOv5 load attempt ({e5}). Trying ultralytics YOLO...")

                # 2. Fallback to ultralytics YOLOv8 if v5 hub fails
                if not model_loaded:
                    try:
                        from ultralytics import YOLO
                        _model = YOLO(config.MODEL_PATH)
                        print("✅ YOLOv8 model loaded successfully.")
                    except Exception as e8:
                        raise RuntimeError(f"Failed to load detection model: {e8}")

    return _model

def get_ocr_reader():
    """Lazy-loads EasyOCR reader"""
    global _ocr_reader
    if _ocr_reader is None:
        with _model_lock:
            if _ocr_reader is None:
                import easyocr
                print("👁️ Initializing EasyOCR Reader (English)...")
                _ocr_reader = easyocr.Reader(['en'], verbose=False)
                print("✅ EasyOCR initialized.")
    return _ocr_reader


# ============================================================
#  LICENSE PLATE CLEANING & RECTIFICATION (ANPR)
# ============================================================

def clean_plate_text(raw_text):
    """Clean and validate Indian license plate pattern"""
    cleaned = re.sub(r'[^A-Z0-9]', '', raw_text.upper())
    
    # Standard Indian Plate: XX 00 XX 0000 or XX 00 X 0000 (e.g. MH12AB1234, DL3C1234)
    pattern = r'^[A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{4}$'
    if re.match(pattern, cleaned):
        return cleaned
    
    # Check if length is reasonable for license plates
    if 6 <= len(cleaned) <= 12:
        return cleaned
    
    return cleaned if len(cleaned) >= 4 else "UNCLEAR"

def read_number_plate(plate_crop):
    """Runs enhanced image filtering and OCR on cropped license plate"""
    if plate_crop is None or plate_crop.size == 0 or plate_crop.shape[0] < 8 or plate_crop.shape[1] < 15:
        return "UNCLEAR"

    try:
        reader = get_ocr_reader()
        # 1. Image Enhancement pipeline
        gray = cv2.cvtColor(plate_crop, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC)
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        
        # Otsu thresholding
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        ocr_results = reader.readtext(thresh)
        if not ocr_results:
            ocr_results = reader.readtext(plate_crop)

        raw_text = ' '.join([r[1] for r in ocr_results])
        return clean_plate_text(raw_text)

    except Exception as e:
        print(f"⚠️ OCR reading notice: {e}")
        return "UNCLEAR"


# ============================================================
#  TRIPLE RIDING SPATIAL REASONING
# ============================================================

def is_inside(inner_box, outer_box):
    """
    Checks if inner bounding box (helmet/head) is associated with outer box (motorcycle/rider),
    expanding upward 50% for rider heads.
    """
    ix1, iy1, ix2, iy2 = inner_box
    ox1, oy1, ox2, oy2 = outer_box

    height = oy2 - oy1
    expanded_oy1 = int(oy1 - height * 0.5)  # Expand upward for rider heads

    width = ox2 - ox1
    expanded_ox1 = int(ox1 - width * 0.15)
    expanded_ox2 = int(ox2 + width * 0.15)

    cx = (ix1 + ix2) / 2
    cy = (iy1 + iy2) / 2

    return (expanded_ox1 <= cx <= expanded_ox2) and (expanded_oy1 <= cy <= oy2)


# ============================================================
#  ANTI-SPAM COOLDOWN & DE-DUPLICATION ENGINE
# ============================================================

class ViolationTracker:
    def __init__(self, cooldown_seconds=30):
        self.cooldown_seconds = cooldown_seconds
        self.last_seen_plates = {}  # {plate: timestamp}
        self.last_unclear_time = 0
        self.lock = threading.Lock()

    def should_trigger_violation(self, plate, violations):
        if not violations:
            return False

        now = time.time()
        with self.lock:
            if plate and plate != "UNCLEAR":
                last_time = self.last_seen_plates.get(plate, 0)
                if now - last_time < self.cooldown_seconds:
                    return False
                self.last_seen_plates[plate] = now
                return True
            else:
                # If plate is UNCLEAR, prevent multiple logs per vehicle pass (5s cooldown)
                if now - self.last_unclear_time < 5.0:
                    return False
                self.last_unclear_time = now
                return True

tracker = ViolationTracker(cooldown_seconds=config.PLATE_COOLDOWN_SECONDS)


# ============================================================
#  DRAW HUD OVERLAY
# ============================================================

def draw_hud_overlay(frame, violations, plate_text, lane_name="Lane 01"):
    h, w = frame.shape[:2]
    annotated = frame.copy()

    # Top Control Room Bar
    cv2.rectangle(annotated, (0, 0), (w, 52), (15, 23, 42), -1)
    cv2.line(annotated, (0, 52), (w, 52), (51, 65, 85), 2)

    # Toll Header Info (Left)
    cv2.putText(annotated, f"TOLL ENFORCEMENT | {lane_name.upper()}", (16, 32),
                cv2.FONT_HERSHEY_DUPLEX, 0.7, (241, 245, 249), 1)

    # Live Timestamp (Right)
    ts = datetime.datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
    (tw, _), _ = cv2.getTextSize(ts, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
    cv2.putText(annotated, ts, (w - tw - 16, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (148, 163, 184), 1)

    # Violation Notification Panel
    if violations:
        bar_height = 54 + (len(set(violations)) * 36)
        cv2.rectangle(annotated, (0, 53), (380, 53 + bar_height), (127, 29, 29), -1)
        cv2.rectangle(annotated, (0, 53), (380, 53 + bar_height), (239, 68, 68), 2)

        cv2.putText(annotated, "TRAFFIC VIOLATION DETECTED", (16, 85),
                    cv2.FONT_HERSHEY_DUPLEX, 0.65, (254, 202, 202), 2)

        y = 118
        for v in set(violations):
            cv2.putText(annotated, f"  >> {v}", (16, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
            y += 36
    else:
        # Green Safe Pill
        # cv2.rectangle(annotated, (16, 62), (230, 92), (20, 83, 45), -1)
        # cv2.rectangle(annotated, (16, 62), (230, 92), (34, 197, 94), 1)
        cv2.putText(annotated, "[OK] NO VIOLATION", (26, 83),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (220, 252, 231), 1)

    # Plate Number Display (Bottom Right)
    plate_label = f"PLATE: {plate_text}" if plate_text else "PLATE: SCANNING..."
    plate_color = (0, 220, 220) if (plate_text and plate_text != "UNCLEAR") else (148, 163, 184)
    (pw, ph), _ = cv2.getTextSize(plate_label, cv2.FONT_HERSHEY_DUPLEX, 0.75, 2)
    px, py = w - pw - 25, h - 20
    cv2.rectangle(annotated, (px - 10, py - ph - 10), (w - 10, h - 10), (15, 23, 42), -1)
    cv2.rectangle(annotated, (px - 10, py - ph - 10), (w - 10, h - 10), (51, 65, 85), 2)
    cv2.putText(annotated, plate_label, (px, py),
                cv2.FONT_HERSHEY_DUPLEX, 0.75, plate_color, 2)

    return annotated


# ============================================================
#  FULL FRAME DETECTION PIPELINE
# ============================================================

def process_frame(frame, lane_id="LANE_01", lane_name="Lane 01", trigger_actions=True):
    """
    Executes complete AI pipeline:
    1. YOLO detection for helmets, riders/motorcycles, plates
    2. Triple riding spatial validation
    3. Plate crop & OCR extraction
    4. HUD rendering
    5. Database recording & Rider Email dispatch if violation triggers
    """
    model = get_yolo_model()

    rider_boxes = []
    helmet_boxes = []
    no_helmet_boxes = []
    plate_boxes = []
    violations = []
    plate_text = ""
    best_plate_crop = None

    raw_detections = []

    # Run inference depending on model architecture
    if type(model).__name__ == 'AutoShape' or 'models.common' in str(type(model)):
        results = model(frame)
        if len(results.xyxy) > 0 and len(results.xyxy[0]) > 0:
            for row in results.xyxy[0].cpu().numpy():
                x1, y1, x2, y2, conf, cls_id = row
                if conf >= config.CONFIDENCE_THRESHOLD:
                    label = model.names.get(int(cls_id), str(int(cls_id)))
                    raw_detections.append((int(x1), int(y1), int(x2), int(y2), float(conf), label))
    else:  # YOLOv8
        results = model(frame, verbose=False, conf=config.CONFIDENCE_THRESHOLD)[0]
        for box in results.boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            label = model.names.get(cls_id, str(cls_id))
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            raw_detections.append((x1, y1, x2, y2, conf, label))

    # Parse and categorize detections
    for x1, y1, x2, y2, conf, label in raw_detections:
        color = config.COLORS.get(label, (0, 255, 255))
        lbl_lower = label.lower()

        # Draw box on frame
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f"{label} {conf:.2f}", (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

        if lbl_lower in ('motorcycle', 'rider'):
            rider_boxes.append((x1, y1, x2, y2))
        elif lbl_lower in ('helmet', 'with helmet'):
            helmet_boxes.append((x1, y1, x2, y2))
        elif lbl_lower in ('no-helmet', 'without helmet'):
            no_helmet_boxes.append((x1, y1, x2, y2))
            if 'NO HELMET' not in violations:
                violations.append('NO HELMET')
        elif lbl_lower in ('numberplate', 'number plate'):
            plate_boxes.append((x1, y1, x2, y2))
            crop = frame[y1:y2, x1:x2]
            if crop.size > 0:
                best_plate_crop = crop.copy()
                extracted_text = read_number_plate(crop)
                if extracted_text and extracted_text != "UNCLEAR":
                    plate_text = extracted_text
                elif not plate_text:
                    plate_text = extracted_text

    # Triple Riding Logic: Check multiple heads/helmets associated with motorcycle
    for rider_box in rider_boxes:
        count = 0
        for hbox in helmet_boxes:
            if is_inside(hbox, rider_box):
                count += 1
        for nhbox in no_helmet_boxes:
            if is_inside(nhbox, rider_box):
                count += 1

        if count == 0:
            count = len(helmet_boxes) + len(no_helmet_boxes)

        if count > 2 and 'TRIPLE RIDING' not in violations:
            violations.append('TRIPLE RIDING')

    # Draw HUD overlay
    annotated_frame = draw_hud_overlay(frame, violations, plate_text, lane_name)

    violation_record = None

    # Check if we should log violation and email the rider
    if violations and trigger_actions:
        should_alert = tracker.should_trigger_violation(plate_text, violations)
        if should_alert:
            config.VIOLATIONS_DIR.mkdir(parents=True, exist_ok=True)
            config.PLATES_DIR.mkdir(parents=True, exist_ok=True)
            
            timestamp_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
            image_filename = f"violation_{timestamp_str}.jpg"
            image_path = config.VIOLATIONS_DIR / image_filename
            cv2.imwrite(str(image_path), annotated_frame)

            plate_filename = f"plate_{timestamp_str}.jpg"
            plate_path = config.PLATES_DIR / plate_filename
            if best_plate_crop is not None and best_plate_crop.size > 0:
                cv2.imwrite(str(plate_path), best_plate_crop)
            else:
                plate_path = None

            # 1. Record in SQLite Database
            violation_record = record_violation(
                plate_number=plate_text or "UNCLEAR",
                violations=violations,
                lane_id=lane_id,
                image_path=str(image_path),
                plate_crop_path=str(plate_path) if plate_path else None
            )

            # 2. Dispatch E-Challan Email to the Rider
            email_result = send_violation_email(violation_record)
            print(f"🚨 Violation Logged: Challan {violation_record['challan_no']} | Plate: {plate_text} | Violations: {violations}")

    return {
        "annotated_frame": annotated_frame,
        "violations": violations,
        "plate_text": plate_text,
        "plate_crop": best_plate_crop,
        "violation_record": violation_record
    }

