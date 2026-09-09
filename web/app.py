"""
Toll Plaza Traffic Violation & E-Challan Enforcement System
FastAPI Backend & Officer Control Center Web Service
"""

import os
import io
import csv
import time
import datetime
import threading
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, File, UploadFile, Query, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import cv2
import numpy as np

from core.config import config
from core.database import (
    get_analytics_stats, get_violations, get_violation_by_challan,
    update_violation_status, update_violation_plate, lookup_rto,
    get_rto_records, upsert_rto_record, get_email_logs, record_violation
)
from core.mailer import send_violation_email, send_test_email
from core.detector import process_frame

app = FastAPI(title="Toll Plaza AI Violation System", version="2.0.0")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static & Template directories
BASE_DIR = config.BASE_DIR
web_dir = BASE_DIR / "web"
templates = Jinja2Templates(directory=str(web_dir / "templates"))

app.mount("/static", StaticFiles(directory=str(web_dir / "static")), name="static")

# Mount outputs so evidence photos can be served to browser
config.VIOLATIONS_DIR.mkdir(parents=True, exist_ok=True)
config.PLATES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/outputs/violations", StaticFiles(directory=str(config.VIOLATIONS_DIR)), name="violations_img")
app.mount("/outputs/plates", StaticFiles(directory=str(config.PLATES_DIR)), name="plates_img")


# ============================================================
#  LIVE CAMERA STREAMING (MJPEG)
# ============================================================

class CameraStreamManager:
    def __init__(self):
        self.cap = None
        self.source = 0  # Default webcam 0
        self.is_running = False
        self.lock = threading.Lock()
        self.current_frame = None
        self.lane_id = "LANE_01"
        self.lane_name = "Lane 01 - Two-Wheeler Priority"

    def set_source(self, source, lane_id="LANE_01", lane_name="Lane 01"):
        with self.lock:
            if self.cap is not None:
                try:
                    self.cap.release()
                except:
                    pass
            self.source = int(source) if str(source).isdigit() else str(source)
            self.lane_id = lane_id
            self.lane_name = lane_name
            self.cap = cv2.VideoCapture(self.source)
            self.is_running = self.cap.isOpened()
            print(f"🎥 Camera switched to {self.source} (Active: {self.is_running})")
            return self.is_running

    def get_frame(self):
        with self.lock:
            if self.cap is None or not self.cap.isOpened():
                self.cap = cv2.VideoCapture(self.source)
                if not self.cap.isOpened():
                    # Generate a clean test standby frame
                    standby = np.zeros((480, 640, 3), dtype=np.uint8)
                    standby[:] = (20, 24, 39)
                    cv2.putText(standby, f"CAM STANDBY: {self.lane_name}", (50, 200),
                                cv2.FONT_HERSHEY_DUPLEX, 0.8, (148, 163, 184), 2)
                    cv2.putText(standby, "Select Camera Source or Upload File", (50, 250),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 116, 139), 1)
                    ts = datetime.datetime.now().strftime("%H:%M:%S")
                    cv2.putText(standby, ts, (50, 300), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (56, 189, 248), 1)
                    return standby, [], ""

            ret, frame = self.cap.read()
            if not ret:
                # Loop video if source is a video file
                if isinstance(self.source, str) and os.path.exists(self.source):
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self.cap.read()
                if not ret:
                    standby = np.zeros((480, 640, 3), dtype=np.uint8)
                    standby[:] = (20, 24, 39)
                    cv2.putText(standby, "FEED INTERRUPTED / RECONNECTING...", (50, 240),
                                cv2.FONT_HERSHEY_DUPLEX, 0.7, (239, 68, 68), 2)
                    return standby, [], ""

            res = process_frame(frame, lane_id=self.lane_id, lane_name=self.lane_name, trigger_actions=True)
            return res["annotated_frame"], res["violations"], res["plate_text"]

camera_mgr = CameraStreamManager()


def mjpeg_generator():
    frame_count = 0
    while True:
        frame_count += 1
        annotated, violations, plate = camera_mgr.get_frame()
        ret, jpeg = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 75])
        if not ret:
            continue
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
        time.sleep(0.04)  # ~25 FPS


# ============================================================
#  PAGE ROUTES
# ============================================================

@app.get("/", response_class=HTMLResponse)
def serve_dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "config": config,
            "lanes": config.DEFAULT_LANES,
        }
    )

@app.get("/challan/{challan_no}/print", response_class=HTMLResponse)
def print_challan(request: Request, challan_no: str):
    v = get_violation_by_challan(challan_no)
    if not v:
        return HTMLResponse("<h3>Challan not found</h3>", status_code=404)
    
    # Calculate due date (15 days from violation date)
    try:
        v_date = datetime.datetime.strptime(v["date"], "%Y-%m-%d")
        due_date = (v_date + datetime.timedelta(days=15)).strftime("%d %B %Y")
    except:
        due_date = "15 Days from Notice"

    # Image URLs
    img_url = f"/outputs/violations/{os.path.basename(v['image_path'])}" if v.get("image_path") else ""
    plate_url = f"/outputs/plates/{os.path.basename(v['plate_crop_path'])}" if v.get("plate_crop_path") else ""

    v_list = [item.strip() for item in v.get("violation_types", "").split(",") if item.strip()]

    return templates.TemplateResponse(
        request=request,
        name="challan_print.html",
        context={
            "v": v,
            "v_list": v_list,
            "due_date": due_date,
            "img_url": img_url,
            "plate_url": plate_url,
            "config": config,
        }
    )


# ============================================================
#  ANALYTICS & VIOLATIONS REST API
# ============================================================

@app.get("/api/stats")
def api_stats():
    return JSONResponse(get_analytics_stats())

@app.get("/api/violations")
def api_get_violations(
    search: Optional[str] = None,
    status: Optional[str] = None,
    lane: Optional[str] = None,
    date: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    rows = get_violations(search=search, status=status, lane=lane, date=date, limit=limit, offset=offset)
    # Inject relative image URLs
    for r in rows:
        if r.get("image_path"):
            r["image_url"] = f"/outputs/violations/{os.path.basename(r['image_path'])}"
        else:
            r["image_url"] = ""
        if r.get("plate_crop_path"):
            r["plate_crop_url"] = f"/outputs/plates/{os.path.basename(r['plate_crop_path'])}"
        else:
            r["plate_crop_url"] = ""
    return JSONResponse(rows)

@app.get("/api/violations/{challan_no}")
def api_get_violation_detail(challan_no: str):
    v = get_violation_by_challan(challan_no)
    if not v:
        return JSONResponse({"error": "Challan not found"}, status_code=404)
    
    if v.get("image_path"):
        v["image_url"] = f"/outputs/violations/{os.path.basename(v['image_path'])}"
    if v.get("plate_crop_path"):
        v["plate_crop_url"] = f"/outputs/plates/{os.path.basename(v['plate_crop_path'])}"

    # Get RTO details
    rto = lookup_rto(v.get("plate_number", ""))
    v["rto"] = rto
    return JSONResponse(v)

@app.post("/api/violations/{challan_no}/status")
def api_update_status(challan_no: str, status: str = Form(...), notes: Optional[str] = Form(None)):
    updated = update_violation_status(challan_no, status, notes)
    if not updated:
        return JSONResponse({"error": "Failed to update"}, status_code=400)
    return JSONResponse({"success": True, "violation": updated})

@app.post("/api/violations/{challan_no}/plate")
def api_update_plate(challan_no: str, plate: str = Form(...)):
    updated = update_violation_plate(challan_no, plate)
    if not updated:
        return JSONResponse({"error": "Failed to update plate"}, status_code=400)
    return JSONResponse({"success": True, "violation": updated})

@app.post("/api/violations/{challan_no}/resend-email")
def api_resend_email(challan_no: str, custom_email: Optional[str] = Form(None)):
    v = get_violation_by_challan(challan_no)
    if not v:
        return JSONResponse({"error": "Challan not found"}, status_code=404)
    res = send_violation_email(v, custom_receiver=custom_email)
    return JSONResponse(res)


# ============================================================
#  RTO VEHICLE REGISTRY REST API
# ============================================================

@app.get("/api/rto/lookup/{plate}")
def api_lookup_rto(plate: str):
    info = lookup_rto(plate)
    return JSONResponse(info)

@app.get("/api/rto/list")
def api_list_rto(search: Optional[str] = None):
    records = get_rto_records(search=search)
    return JSONResponse(records)

@app.post("/api/rto/upsert")
def api_upsert_rto(
    plate_number: str = Form(...),
    owner_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    vehicle_model: str = Form(...),
    rto_office: str = Form("National RTO"),
    puc_valid_until: str = Form("2027-12-31"),
    insurance_valid_until: str = Form("2027-12-31"),
    status: str = Form("ACTIVE")
):
    record = {
        "plate_number": plate_number,
        "owner_name": owner_name,
        "email": email,
        "phone": phone,
        "vehicle_model": vehicle_model,
        "rto_office": rto_office,
        "puc_valid_until": puc_valid_until,
        "insurance_valid_until": insurance_valid_until,
        "status": status,
        "registration_date": datetime.date.today().isoformat()
    }
    upsert_rto_record(record)
    return JSONResponse({"success": True, "record": record})


# ============================================================
#  EMAIL LOGS / AUDIT TRAIL REST API
# ============================================================

@app.get("/api/email/logs")
def api_get_email_logs():
    logs = get_email_logs(limit=100)
    return JSONResponse(logs)

@app.post("/api/email/test")
def api_test_email(email: str = Form(...)):
    res = send_test_email(email)
    return JSONResponse(res)


# ============================================================
#  IMAGE & VIDEO PROCESSING ENDPOINTS
# ============================================================

@app.post("/api/process/image")
async def api_process_image(file: UploadFile = File(...), lane_id: str = Form("LANE_01")):
    config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    contents = await file.read()
    
    # Save input file
    in_path = config.UPLOADS_DIR / f"upload_{int(time.time())}_{file.filename}"
    with open(in_path, 'wb') as f:
        f.write(contents)

    # Read image with OpenCV
    nparr = np.frombuffer(contents, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if frame is None:
        return JSONResponse({"error": "Invalid image file"}, status_code=400)

    lane_name = "Lane 01 - Two-Wheeler Priority"
    if lane_id == "LANE_02":
        lane_name = "Lane 02 - Hybrid FastLane"
    elif lane_id == "LANE_03":
        lane_name = "Lane 03 - Commercial / Heavy"

    # Run AI pipeline
    res = process_frame(frame, lane_id=lane_id, lane_name=lane_name, trigger_actions=True)

    # Save output preview image
    preview_filename = f"preview_{int(time.time())}.jpg"
    preview_path = config.VIOLATIONS_DIR / preview_filename
    cv2.imwrite(str(preview_path), res["annotated_frame"])

    response_data = {
        "success": True,
        "violations": res["violations"],
        "plate_text": res["plate_text"],
        "preview_url": f"/outputs/violations/{preview_filename}",
        "violation_record": res["violation_record"]
    }
    return JSONResponse(response_data)


# ============================================================
#  LIVE CAMERA CONTROLLER & MJPEG FEED
# ============================================================

@app.get("/api/stream/live")
def api_live_feed():
    return StreamingResponse(mjpeg_generator(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.post("/api/stream/control")
def api_stream_control(source: str = Form(...), lane_id: str = Form("LANE_01"), lane_name: str = Form("Lane 01")):
    success = camera_mgr.set_source(source, lane_id=lane_id, lane_name=lane_name)
    return JSONResponse({"success": success, "source": source, "lane_id": lane_id, "active": success})


# ============================================================
#  CSV EXPORT REPORT
# ============================================================

@app.get("/api/export/csv")
def export_csv():
    rows = get_violations(limit=5000)
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Challan No", "Date", "Time", "Vehicle Plate", "Violation Offenses",
        "Fine Amount (INR)", "Status", "Lane", "Location", "Owner Name",
        "Rider Email", "Phone", "Vehicle Model", "Email Sent"
    ])

    for r in rows:
        writer.writerow([
            r["challan_no"],
            r["date"],
            r["time"],
            r["plate_number"],
            r["violation_types"],
            r["fine_amount"],
            r["status"],
            r["lane_name"],
            r["location"],
            r["rider_name"],
            r["rider_email"],
            r["rider_phone"],
            r["vehicle_model"],
            "Yes" if r["email_sent"] else "No"
        ])

    output.seek(0)
    filename = f"toll_violations_report_{datetime.date.today().strftime('%Y%m%d')}.csv"
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ============================================================
#  SYSTEM CONFIGURATION API
# ============================================================

@app.get("/api/config")
def api_get_config():
    return JSONResponse({
        "toll_location": config.TOLL_LOCATION,
        "toll_plaza_code": config.TOLL_PLAZA_CODE,
        "highway_name": config.HIGHWAY_NAME,
        "operator_name": config.OPERATOR_NAME,
        "police_jurisdiction": config.POLICE_JURISDICTION,
        "fines": config.FINES,
        "email_enabled": config.ENABLE_EMAIL,
        "email_sender": config.EMAIL_SENDER,
        "default_test_email": config.DEFAULT_TEST_EMAIL,
        "smtp_host": config.SMTP_HOST,
        "has_password": bool(config.EMAIL_PASSWORD)
    })

@app.post("/api/config")
def api_save_config(
    toll_location: str = Form(...),
    fine_no_helmet: int = Form(1000),
    fine_triple_riding: int = Form(1000),
    email_sender: str = Form(...),
    email_password: Optional[str] = Form(None),
    default_test_email: str = Form(...)
):
    config.TOLL_LOCATION = toll_location
    config.FINES["NO HELMET"]["amount"] = fine_no_helmet
    config.FINES["TRIPLE RIDING"]["amount"] = fine_triple_riding
    config.EMAIL_SENDER = email_sender
    if email_password:
        config.EMAIL_PASSWORD = email_password
    config.DEFAULT_TEST_EMAIL = default_test_email
    return JSONResponse({"success": True, "message": "Settings updated successfully."})

