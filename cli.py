"""
============================================================
  TOLL NAKA TRAFFIC VIOLATION & E-CHALLAN SYSTEM (CLI MODE)
  Detects : Helmet | Triple Riding | Number Plate
  Features: EasyOCR | RTO Lookup | Automated Email | Database
  Sources : Image | Video File | Webcam | IP/RTSP Camera
============================================================
"""

import cv2
import os
import datetime
from pathlib import Path

from core.config import config
from core.database import init_db, record_violation, get_violations, lookup_rto
from core.detector import process_frame, draw_hud_overlay
from core.mailer import send_violation_email

def test_image(img_path):
    frame = cv2.imread(img_path)
    if frame is None:
        print(f"  ❌ Image not found: {img_path}")
        return

    res = process_frame(frame, lane_id="LANE_01", lane_name="Lane 01 - Two-Wheeler Priority", trigger_actions=True)
    annotated = res["annotated_frame"]
    violations = res["violations"]
    plate_text = res["plate_text"]
    v_record = res["violation_record"]

    print("\n" + "="*50)
    print("  TOLL VIOLATION DETECTION RESULT")
    print("="*50)
    print(f"  Image           : {os.path.basename(img_path)}")
    print(f"  Plate Detected  : {plate_text if plate_text else 'NOT DETECTED'}")
    
    if plate_text and plate_text != "UNCLEAR":
        rto = lookup_rto(plate_text)
        print(f"  Registered Owner: {rto['owner_name']}")
        print(f"  Rider Email     : {rto['email']}")
        print(f"  Vehicle Model   : {rto['vehicle_model']}")

    if violations:
        print("\n  🚨 VIOLATIONS DETECTED:")
        for v in set(violations):
            print(f"    • {v}")
        if v_record:
            print(f"  📄 E-Challan ID : {v_record['challan_no']}")
            print(f"  💰 Total Fine   : ₹{v_record['fine_amount']:,}")
            print(f"  📧 Email Alert  : Dispatched to {v_record['rider_email']}")
    else:
        print("  ✅ Clean Scan: No traffic infractions observed.")
    print("="*50 + "\n")

    os.makedirs("outputs", exist_ok=True)
    out_path = f"outputs/cli_output_{os.path.basename(img_path)}"
    cv2.imwrite(out_path, annotated)
    print(f"  💾 Annotated evidence saved to: {out_path}")

    cv2.imshow("Toll Violation Detection - Image Test", annotated)
    cv2.waitKey(4000)
    cv2.destroyAllWindows()

def run_video_stream(cap, source_label="Camera"):
    frame_count = 0
    print(f"\n  ▶️  Started Surveillance Stream: {source_label}")
    print("  Press 'Q' or ESC in the video window to stop\n")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        # Process every 2nd frame for real-time speed
        if frame_count % 2 == 0:
            res = process_frame(frame, lane_id="LANE_01", lane_name=source_label, trigger_actions=True)
            display_frame = res["annotated_frame"]
        else:
            display_frame = frame

        cv2.imshow(f"Toll Surveillance — {source_label}", display_frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q') or key == 27:
            print("\n  ⛔ Stream stopped by officer.")
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"  ✅ Stream finished. {frame_count} frames processed.")

def view_logs():
    records = get_violations(limit=20)
    if not records:
        print("\n  No violations recorded yet.")
        return

    print("\n" + "="*80)
    print("  RECENT E-CHALLAN VIOLATIONS LOG (LAST 20)")
    print("="*80)
    print(f"{'Challan No':<18} {'Date/Time':<18} {'Plate':<12} {'Offenses':<20} {'Fine':<8} {'Status'}")
    print("-"*80)
    for r in records:
        dt = f"{r['date']} {r['time'][:5]}"
        print(f"{r['challan_no']:<18} {dt:<18} {r['plate_number']:<12} {r['violation_types']:<20} ₹{r['fine_amount']:<7} {r['status']}")
    print("="*80 + "\n")

def main():
    init_db()
    print("\n" + "="*60)
    print("    TOLL PLAZA TRAFFIC VIOLATION SYSTEM — CLI")
    print("="*60)
    print(f"  Plaza Location : {config.TOLL_LOCATION}")
    print(f"  AI Model Path  : {config.MODEL_PATH}")
    print(f"  Database       : {config.DB_PATH}")
    print("="*60)

    while True:
        print("\n  SELECT SURVEILLANCE SOURCE / MODE:")
        print("  ──────────────────────────────────────────")
        print("  [1] Test on Image File")
        print("  [2] Test on Video File")
        print("  [3] Live Camera — Webcam (ID 0 / 1)")
        print("  [4] Live Camera — IP / RTSP Stream")
        print("  [5] View E-Challan Violations Registry")
        print("  [6] Launch Full Web Dashboard (Officer UI)")
        print("  [0] Exit")
        print("  ──────────────────────────────────────────")

        choice = input("  Enter option (0-6): ").strip()

        if choice == '1':
            path = input("  Enter image file path: ").strip().strip('"')
            if os.path.exists(path):
                test_image(path)
            else:
                print(f"  ❌ File not found: {path}")

        elif choice == '2':
            path = input("  Enter video file path: ").strip().strip('"')
            if os.path.exists(path):
                cap = cv2.VideoCapture(path)
                run_video_stream(cap, source_label=f"Video: {os.path.basename(path)}")
            else:
                print(f"  ❌ File not found: {path}")

        elif choice == '3':
            cam_id = input("  Camera ID [0=built-in, 1=external] (default 0): ").strip()
            cam_id = int(cam_id) if cam_id.isdigit() else 0
            cap = cv2.VideoCapture(cam_id)
            if not cap.isOpened():
                print(f"  ❌ Cannot open webcam ID {cam_id}")
            else:
                run_video_stream(cap, source_label=f"Webcam Lane {cam_id}")

        elif choice == '4':
            url = input("  Enter RTSP / HTTP camera stream URL: ").strip()
            cap = cv2.VideoCapture(url)
            if not cap.isOpened():
                print("  ❌ Failed to connect to stream.")
            else:
                run_video_stream(cap, source_label=f"RTSP Lane")

        elif choice == '5':
            view_logs()

        elif choice == '6':
            print("\n  🚀 Starting Web Dashboard on http://127.0.0.1:8000 ...")
            import uvicorn
            uvicorn.run("web.app:app", host="0.0.0.0", port=8000, reload=False)

        elif choice == '0':
            print("\n  System shutdown. Goodbye!")
            break
        else:
            print("  ❌ Invalid choice. Enter 0 to 6.")

if __name__ == '__main__':
    main()
