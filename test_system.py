import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
"""
Toll Plaza Traffic Violation System - Automated Verification Test
"""

import os
import sys
import datetime
from pathlib import Path
import numpy as np
import cv2

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.config import config
from core.database import init_db, lookup_rto, record_violation, get_violations, get_analytics_stats
from core.mailer import generate_echallan_html, send_violation_email

def run_tests():
    print("\n" + "="*60)
    print(" 🧪 RUNNING AUTOMATED VERIFICATION SUITE")
    print("="*60)

    # 1. Test Model Presence
    print("1. Checking YOLOv8 model file...")
    assert os.path.exists(config.MODEL_PATH), f"Model missing at {config.MODEL_PATH}"
    print(f"   ✅ Model found: {config.MODEL_PATH} ({os.path.getsize(config.MODEL_PATH):,} bytes)")

    # 2. Test Database & Seed Data
    print("\n2. Testing SQLite Database & RTO Registry...")
    init_db()
    rto = lookup_rto("MH12AB1234")
    assert rto["is_registered"] is True, "RTO lookup failed for seed plate"
    assert "Gaurav" in rto["owner_name"], "RTO owner name mismatch"
    print(f"   ✅ RTO lookup verified: MH12AB1234 -> {rto['owner_name']} ({rto['email']})")

    # 3. Test Violation Record Creation & Fine Calculation
    print("\n3. Testing Violation Recording & Fine Calculation...")
    v = record_violation(
        plate_number="MH12AB1234",
        violations=["NO HELMET", "TRIPLE RIDING"],
        lane_id="LANE_01"
    )
    assert v is not None, "Failed to record violation"
    assert v["fine_amount"] == 2000, f"Expected fine 2000, got {v['fine_amount']}"
    assert "ECH-" in v["challan_no"], "Invalid challan number format"
    print(f"   ✅ Violation logged: {v['challan_no']} | Fine: ₹{v['fine_amount']} | Rider: {v['rider_name']}")

    # 4. Test E-Challan HTML Generator
    print("\n4. Testing E-Challan HTML Summons Generator...")
    html = generate_echallan_html(v)
    assert "E-CHALLAN STATUTORY NOTICE" in html, "Missing header in HTML"
    assert v["challan_no"] in html, "Challan number missing in HTML"
    assert "₹2,000" in html, "Fine amount missing in HTML"
    print(f"   ✅ HTML summons generated successfully ({len(html):,} bytes)")

    # 5. Test Email Dispatcher (Outbox mode)
    print("\n5. Testing Email Dispatcher...")
    mail_res = send_violation_email(v)
    assert mail_res["success"] is True, "Mail dispatch failed"
    print(f"   ✅ Email dispatched: Status = {mail_res['status']} -> {mail_res['recipient']}")

    # 6. Test Model Loading & Inference
    print("\n6. Testing YOLOv8 Model Loading...")
    from core.detector import get_yolo_model, process_frame
    model = get_yolo_model()
    print("   ✅ YOLO model initialized in memory")

    # Create synthetic test frame (640x480) with a mock license plate region
    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    test_frame[:] = (70, 70, 70)
    # Draw a simulated yellow Indian number plate: MH 12 AB 1234
    cv2.rectangle(test_frame, (200, 320), (440, 400), (0, 220, 220), -1)
    cv2.rectangle(test_frame, (200, 320), (440, 400), (0, 0, 0), 3)
    cv2.putText(test_frame, "MH 12 AB 1234", (210, 375), cv2.FONT_HERSHEY_DUPLEX, 1.0, (0, 0, 0), 2)
    
    test_img_path = config.BASE_DIR / "test_assets" / "synthetic_test.jpg"
    cv2.imwrite(str(test_img_path), test_frame)

    print("\n7. Testing AI Frame Processing Pipeline...")
    res = process_frame(test_frame, lane_id="LANE_01", lane_name="Lane 01", trigger_actions=False)
    assert "annotated_frame" in res, "Annotated frame missing in response"
    print("   ✅ Frame processing pipeline executed cleanly without errors")

    # 8. Test Analytics Query
    print("\n8. Testing Analytics & KPI Queries...")
    stats = get_analytics_stats()
    assert stats["total_violations"] >= 1, "Violation count should be >= 1"
    assert stats["total_fines"] >= 2000, "Fine amount should be >= 2000"
    print(f"   ✅ Analytics verified: Total Violations = {stats['total_violations']}, Total Fines = ₹{stats['total_fines']:,}")

    print("\n" + "="*60)
    print(" 🎉 ALL 8 VERIFICATION TESTS PASSED PERFECTLY!")
    print("="*60 + "\n")

if __name__ == '__main__':
    run_tests()

