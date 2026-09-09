"""
Toll Plaza Traffic Violation & E-Challan Enforcement System
Configuration Module
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class SystemConfig:
    # --- Paths ---
    BASE_DIR = BASE_DIR
    MODEL_PATH = os.getenv("MODEL_PATH", str(BASE_DIR / "models" / "best.pt"))
    DATA_DIR = BASE_DIR / "data"
    DB_PATH = DATA_DIR / "toll_plaza.db"
    VIOLATIONS_DIR = BASE_DIR / "outputs" / "violations"
    PLATES_DIR = BASE_DIR / "outputs" / "plates"
    UPLOADS_DIR = BASE_DIR / "uploads"
    LOGS_DIR = BASE_DIR / "logs"

    # --- Toll Plaza Metadata ---
    TOLL_LOCATION = os.getenv("TOLL_LOCATION", "NH-48 Khed Shivapur Toll Plaza, Pune")
    TOLL_PLAZA_CODE = os.getenv("TOLL_PLAZA_CODE", "NH48-PUN-07")
    HIGHWAY_NAME = os.getenv("HIGHWAY_NAME", "National Highway 48 (Mumbai-Bengaluru)")
    OPERATOR_NAME = os.getenv("OPERATOR_NAME", "NHAI Traffic Surveillance & Enforcement Wing")
    POLICE_JURISDICTION = os.getenv("POLICE_JURISDICTION", "Highway Safety Police, Pune Zone")

    # --- Detection & AI Parameters ---
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.35))
    OCR_CONFIDENCE_THRESHOLD = float(os.getenv("OCR_CONFIDENCE_THRESHOLD", 0.30))
    PLATE_COOLDOWN_SECONDS = int(os.getenv("PLATE_COOLDOWN_SECONDS", 30))  # Anti-spam deduplication
    
    # Class mapping for best.pt (YOLOv5 trained model)
    CLASSES = {
        0: 'Helmet',
        1: 'No-helmet',
        2: 'Motorcycle',
        3: 'Numberplate'
    }
    COLORS = {
        'Helmet':         (0, 200, 0),     # Green
        'No-helmet':      (0, 0, 255),     # Red
        'Motorcycle':     (255, 140, 0),   # Orange
        'Numberplate':    (0, 220, 220),   # Cyan-Yellow
        'with helmet':    (0, 200, 0),
        'without helmet': (0, 0, 255),
        'rider':          (255, 140, 0),
        'number plate':   (0, 220, 220),
    }

    # --- Statutory Fine Schedule (Motor Vehicles Amendment Act) ---
    FINES = {
        "NO HELMET": {
            "amount": 1000,
            "section": "Section 129 / 177 M.V. Act",
            "description": "Riding two-wheeler without protective headgear (helmet)",
        },
        "TRIPLE RIDING": {
            "amount": 1000,
            "section": "Section 128 / 177 M.V. Act",
            "description": "Carrying more than one pillion rider on two-wheeler",
        },
    }

    # --- Email & Alert Configuration ---
    ENABLE_EMAIL = os.getenv("ENABLE_EMAIL", "True").lower() in ("true", "1", "yes")
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", 465))
    EMAIL_SENDER = os.getenv("EMAIL_SENDER", "tolloperations.nhai@gmail.com")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")  # Google App Password
    DEFAULT_TEST_EMAIL = os.getenv("DEFAULT_TEST_EMAIL", "gauravborse1234567890@gmail.com")
    
    # Fallback to local outbox in database if SMTP is not configured
    MOCK_EMAIL_FALLBACK = True

    # --- Toll Lanes Configuration ---
    DEFAULT_LANES = [
        {"id": "LANE_01", "name": "Lane 01 - Two-Wheeler Priority", "type": "Camera / Webcam", "active": True},
        {"id": "LANE_02", "name": "Lane 02 - Hybrid FastLane", "type": "RTSP / IP Cam", "active": True},
        {"id": "LANE_03", "name": "Lane 03 - Commercial / Heavy", "type": "Video Feed", "active": True},
    ]

config = SystemConfig()
