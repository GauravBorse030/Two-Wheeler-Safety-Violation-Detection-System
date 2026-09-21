<<<<<<< HEAD
﻿# 🚦 TollGuard AI —  safety violation detection system For Two Wheelers at toll plazas & Officer Dashboard & Officer Dashboard
=======
﻿# 🚦 TollGuard AI — safety violation detection system For Two Wheelers at toll plaza.
>>>>>>> f4181613c8d3679d0c4316c05d9cc7bb4435737e

An automated, intelligent traffic violation enforcement and E-Challan management system tailored for Toll Plazas (Toll Nakas). Powered by custom YOLO (`best.pt`), EasyOCR (ANPR), an Indian RTO vehicle registry database, automatic email notification to riders, and a real-time web dashboard for toll plaza officers.

---

## 🌟 Key Features

1. **AI Traffic Infraction Detection**:
   - **No Helmet Detection**: Identifies two-wheeler riders traveling without protective headgear.
   - **Triple Riding Spatial Logic**: Dynamically counts rider heads/helmets associated with each motorcycle bounding box to detect overcrowded two-wheelers (>2 occupants).
   - **License Plate ANPR / OCR**: Uses EasyOCR with image enhancement (Otsu thresholding, Gaussian blur, 2.5x upscale) to extract Indian license plates (e.g., `MH12AB1234`).
   - **Anti-Spam Cooldown Cache**: Suppresses duplicate summons for the same vehicle across consecutive camera frames.

2. **Automated E-Challan & Email Notification to the Rider**:
   - **RTO / Vahan Database Integration**: Queries the license plate against the RTO registry to resolve the registered rider's name, email, phone number, and vehicle model.
   - **Statutory E-Challan Summons**: Generates an official summons letter with unique citation ID (`ECH-YYYYMMDD-XXXX`), date/time, toll lane ID, and itemized fine penalties under the Motor Vehicles Act 1988 (Section 129 No Helmet: ₹1,000; Section 128 Triple Riding: ₹1,000).
   - **Photographic Evidence Attachment**: Embeds the annotated toll camera snapshot with AI bounding boxes directly into the rider's email.
   - **Dual Dispatch Mode**: Supports live Gmail SMTP (with App Password) or graceful Outbox Audit Mode where all summons are viewable and printable in the officer dashboard.

3. **Toll Plaza Officer Control Center (Web Dashboard)**:
   - **Live Camera Feed**: Real-time MJPEG camera stream with live HUD overlay (supports Webcam, IP / RTSP streams, or video files).
   - **Executive Analytics & KPI Cards**: Real-time metrics for total violations, accrued penalties, paid fines, pending reviews, and Chart.js hourly activity bars and violation category breakdown.
   - **E-Challan Management Desk**: Search by plate or challan ID, filter by lane, date, or status (`PENDING_REVIEW`, `CHALLAN_ISSUED`, `PAID`, `DISMISSED`).
   - **Inspection Modal**: Zoom into high-res camera evidence, crop license plate, manually correct OCR typos, re-match RTO, and change citation status.
   - **RTO Vehicle Directory**: Search any vehicle registration or add new test riders and emails.
   - **Email Outbox Inspector**: View every sent or queued summons email with a live HTML preview.
   - **Printable E-Challan Summons Receipt**: Official printable A4 receipt ready for browser printing or saving as PDF (`/challan/{id}/print`).
   - **CSV Export**: One-click download of the complete violations audit log.

4. **Multi-Source Input Support**:
   - Live Webcam (Built-in ID 0 or External USB ID 1).
   - Video file playback.
   - IP / RTSP network camera stream.
   - Single test image upload from dashboard or CLI.

---

## 📁 Project Directory Structure

```
toll_plaza_violation_system/
├── models/
│   └── best.pt               # YOLO trained model (Helmet, No-helmet, Motorcycle, Numberplate)
├── core/
│   ├── config.py             # System configuration, toll metadata, fines schedule
│   ├── database.py           # SQLite database engine, RTO registry, violations tracking
│   ├── detector.py           # YOLO detection, triple-riding spatial logic, EasyOCR ANPR
│   └── mailer.py             # HTML E-Challan email builder & SMTP dispatcher
├── web/
│   ├── app.py                # FastAPI server & REST API
│   ├── templates/
│   │   ├── dashboard.html    # Modern Officer Control Center Single-Page App
│   │   └── challan_print.html# Printable official E-Challan citation receipt
│   └── static/
│       ├── css/styles.css    # Surveillance control room theme styles
│       └── js/dashboard.js   # Real-time polling, Chart.js, modal inspector
├── data/
│   └── toll_plaza.db         # SQLite persistent database
├── outputs/
│   ├── violations/           # High-resolution annotated evidence snapshots
│   └── plates/               # Cropped license plate images
├── test_assets/              # Sample test media
├── cli.py                    # Interactive terminal runner
├── run_dashboard.py          # Python dashboard launcher
├── run_dashboard.bat         # Double-click Windows batch launcher
└── test_system.py            # Automated 8-step verification test suite
```

---

## 🚀 How to Run

### Option 1: Start Officer Web Dashboard (Recommended)
Double-click `run_dashboard.bat` or run:
```bash
python run_dashboard.py
```
Open your browser and navigate to:
👉 **`http://localhost:8000`**

### Option 2: Interactive Terminal Mode (CLI)
```bash
python cli.py
```
Provides quick menu options to test on an image, video file, webcam, IP camera, or view logs.

---

## 📧 How to Configure Real Email Alerts (Gmail)

1. Open the dashboard at `http://localhost:8000` and click the **Toll Settings** tab (or edit `.env` / `core/config.py`).
2. Set **Official Sender Email** to your Gmail address (e.g. `your_email@gmail.com`).
3. Generate a Google App Password:
   - Visit https://myaccount.google.com/apppasswords
   - Select App: *Mail*, Device: *Windows Computer*
   - Copy the 16-character generated password.
4. Enter the password into **Gmail App Password** and click **Save All Settings**.
5. Click **Send Test Email** to verify instant delivery!

*(Note: If no email password is provided, TollGuard safely preserves all generated summons with full photographic evidence inside the **Outbox / Email Audit** tab so testing is 100% functional even offline.)*
