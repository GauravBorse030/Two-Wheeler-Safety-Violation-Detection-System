"""
Toll Plaza Traffic Violation & E-Challan Enforcement System
Database Management Module
"""

import sqlite3
import datetime
import random
import re
from pathlib import Path
from core.config import config

def get_connection():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(config.DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Violations Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS violations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            challan_no TEXT UNIQUE NOT NULL,
            timestamp TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            plate_number TEXT NOT NULL,
            violation_types TEXT NOT NULL,
            lane_id TEXT NOT NULL,
            lane_name TEXT NOT NULL,
            location TEXT NOT NULL,
            fine_amount INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'PENDING_REVIEW',
            rider_name TEXT,
            rider_email TEXT,
            rider_phone TEXT,
            vehicle_model TEXT,
            image_path TEXT,
            plate_crop_path TEXT,
            email_sent INTEGER DEFAULT 0,
            officer_notes TEXT
        )
    ''')

    # 2. RTO Vehicle Registry Table (Links Plate -> Rider Details)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rto_registry (
            plate_number TEXT PRIMARY KEY,
            owner_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            vehicle_model TEXT NOT NULL,
            registration_date TEXT NOT NULL,
            rto_office TEXT NOT NULL,
            puc_valid_until TEXT,
            insurance_valid_until TEXT,
            status TEXT DEFAULT 'ACTIVE'
        )
    ''')

    # 3. Email Outbox / Audit Logs Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS email_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            challan_no TEXT,
            recipient TEXT NOT NULL,
            subject TEXT NOT NULL,
            sent_at TEXT NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT,
            html_preview TEXT
        )
    ''')

    # 4. Toll Lanes Configuration Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS toll_lanes (
            lane_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            camera_source TEXT,
            active INTEGER DEFAULT 1
        )
    ''')

    # 5. System Settings Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    ''')

    # Seed Default Toll Lanes
    for lane in config.DEFAULT_LANES:
        cursor.execute('''
            INSERT OR IGNORE INTO toll_lanes (lane_id, name, type, camera_source, active)
            VALUES (?, ?, ?, ?, ?)
        ''', (lane["id"], lane["name"], lane["type"], "0", 1 if lane["active"] else 0))

    # Seed Sample RTO Vehicle Records (Realistic Indian Plates)
    sample_rto = [
        ("MH12AB1234", "Rahul Ramesh Sharma", "rahul.sharma88@gmail.com", "+91 98220 12345", "Yamaha FZ-S FI 150cc", "2021-04-12", "MH-12 Pune RTO", "2027-04-10", "2027-03-25", "ACTIVE"),
        ("MH14DE5678", "Priya Suresh Patil", "priya.patil92@gmail.com", "+91 97654 32109", "Honda Activa 6G", "2022-08-19", "MH-14 Pimpri Chinchwad", "2027-08-15", "2027-08-01", "ACTIVE"),
        ("MH02XY9999", "Amit Rajendra Verma", "amit.verma.traffic@gmail.com", "+91 99300 88776", "Royal Enfield Classic 350", "2020-01-15", "MH-02 Mumbai West", "2026-12-31", "2027-01-10", "ACTIVE"),
        ("DL03CC4455", "Vikram Singh", "vikram.singh.delhi@gmail.com", "+91 98110 55443", "Bajaj Pulsar NS200", "2023-02-10", "DL-03 Sheikh Sarai Delhi", "2027-02-05", "2027-01-30", "ACTIVE"),
        ("KA05MN7890", "Suresh Kumar", "suresh.k.blr@gmail.com", "+91 94480 66778", "TVS Jupiter 125", "2022-11-05", "KA-05 Bangalore South", "2027-11-01", "2027-10-20", "ACTIVE"),
        ("MH12DE1432", "Rohan Sandeep Deshmukh", "rohan.deshmukh95@gmail.com", "+91 98811 44332", "KTM Duke 200", "2021-09-14", "MH-12 Pune RTO", "2027-09-10", "2027-08-25", "ACTIVE"),
        ("MH15GH3322", "Sneha Anil Kulkarni", "sneha.kulkarni@gmail.com", "+91 98500 77665", "Suzuki Access 125", "2023-05-22", "MH-15 Nashik RTO", "2027-05-18", "2027-05-01", "ACTIVE"),
        ("MH48AA0007", "Gaurav Borse", config.DEFAULT_TEST_EMAIL, "+91 70281 23456", "Hero Splendor Plus", "2022-03-10", "MH-48 Vasai / Shirpur", "2027-03-05", "2027-02-28", "ACTIVE"),
    ]

    for v in sample_rto:
        cursor.execute('''
            INSERT OR IGNORE INTO rto_registry 
            (plate_number, owner_name, email, phone, vehicle_model, registration_date, rto_office, puc_valid_until, insurance_valid_until, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', v)

    conn.commit()
    conn.close()

def normalize_plate(plate):
    if not plate:
        return ""
    return re.sub(r'[^A-Z0-9]', '', plate.upper().strip())

def lookup_rto(plate_number):
    cleaned = normalize_plate(plate_number)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM rto_registry WHERE plate_number = ?', (cleaned,))
    row = cursor.fetchone()
    conn.close()

    if row:
        data = dict(row)
        data["is_registered"] = True
        return data

    # Fallback placeholder for unregistered / new vehicles
    return {
        "plate_number": cleaned or "NOT_DETECTED",
        "owner_name": "Unregistered / Verification Required",
        "email": config.DEFAULT_TEST_EMAIL,
        "phone": "+91 00000 00000",
        "vehicle_model": "Two-Wheeler (Unclassified)",
        "registration_date": datetime.date.today().isoformat(),
        "rto_office": "National Transport Registry",
        "puc_valid_until": "Unknown",
        "insurance_valid_until": "Unknown",
        "status": "UNVERIFIED",
        "is_registered": False
    }

def generate_challan_number():
    date_str = datetime.datetime.now().strftime("%Y%m%d")
    rand_seq = random.randint(1000, 9999)
    return f"ECH-{date_str}-{rand_seq}"

def record_violation(plate_number, violations, lane_id="LANE_01", image_path=None, plate_crop_path=None, notes=None):
    now = datetime.datetime.now()
    cleaned_plate = normalize_plate(plate_number)
    rto_info = lookup_rto(cleaned_plate)

    # Calculate fine
    total_fine = 0
    clean_violations = []
    for v in set(violations):
        v_upper = v.upper()
        clean_violations.append(v_upper)
        if v_upper in config.FINES:
            total_fine += config.FINES[v_upper]["amount"]
        else:
            total_fine += 1000  # Default fine

    challan_no = generate_challan_number()
    lane_name = "Lane 01 - Two-Wheeler Priority"
    if lane_id == "LANE_02":
        lane_name = "Lane 02 - Hybrid FastLane"
    elif lane_id == "LANE_03":
        lane_name = "Lane 03 - Commercial / Heavy"

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO violations (
            challan_no, timestamp, date, time, plate_number, violation_types,
            lane_id, lane_name, location, fine_amount, status,
            rider_name, rider_email, rider_phone, vehicle_model,
            image_path, plate_crop_path, email_sent, officer_notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        challan_no,
        now.isoformat(),
        now.strftime("%Y-%m-%d"),
        now.strftime("%H:%M:%S"),
        cleaned_plate if cleaned_plate else "UNCLEAR",
        ", ".join(clean_violations),
        lane_id,
        lane_name,
        config.TOLL_LOCATION,
        total_fine,
        "CHALLAN_ISSUED" if rto_info["is_registered"] else "PENDING_REVIEW",
        rto_info["owner_name"],
        rto_info["email"],
        rto_info["phone"],
        rto_info["vehicle_model"],
        str(image_path) if image_path else "",
        str(plate_crop_path) if plate_crop_path else "",
        0,
        notes or ""
    ))
    conn.commit()
    inserted_id = cursor.lastrowid
    conn.close()

    return get_violation_by_challan(challan_no)

def get_violation_by_challan(challan_no):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM violations WHERE challan_no = ?', (challan_no,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_violations(search=None, status=None, lane=None, date=None, limit=100, offset=0):
    conn = get_connection()
    cursor = conn.cursor()

    query = 'SELECT * FROM violations WHERE 1=1'
    params = []

    if search:
        s = f"%{search.strip()}%"
        query += ' AND (challan_no LIKE ? OR plate_number LIKE ? OR rider_name LIKE ?)'
        params.extend([s, s, s])

    if status and status != "ALL":
        query += ' AND status = ?'
        params.append(status)

    if lane and lane != "ALL":
        query += ' AND lane_id = ?'
        params.append(lane)

    if date:
        query += ' AND date = ?'
        params.append(date)

    query += ' ORDER BY id DESC LIMIT ? OFFSET ?'
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_violation_status(challan_no, status, notes=None):
    conn = get_connection()
    cursor = conn.cursor()
    if notes:
        cursor.execute('UPDATE violations SET status = ?, officer_notes = ? WHERE challan_no = ?', (status, notes, challan_no))
    else:
        cursor.execute('UPDATE violations SET status = ? WHERE challan_no = ?', (status, challan_no))
    conn.commit()
    conn.close()
    return get_violation_by_challan(challan_no)

def update_violation_plate(challan_no, new_plate):
    cleaned = normalize_plate(new_plate)
    rto = lookup_rto(cleaned)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE violations 
        SET plate_number = ?, rider_name = ?, rider_email = ?, rider_phone = ?, vehicle_model = ?,
            status = CASE WHEN status = 'PENDING_REVIEW' THEN 'CHALLAN_ISSUED' ELSE status END
        WHERE challan_no = ?
    ''', (cleaned, rto["owner_name"], rto["email"], rto["phone"], rto["vehicle_model"], challan_no))
    conn.commit()
    conn.close()
    return get_violation_by_challan(challan_no)

def mark_email_sent(challan_no, sent=1):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE violations SET email_sent = ? WHERE challan_no = ?', (sent, challan_no))
    conn.commit()
    conn.close()

def log_email(challan_no, recipient, subject, status, error_message=None, html_preview=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO email_logs (challan_no, recipient, subject, sent_at, status, error_message, html_preview)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        challan_no,
        recipient,
        subject,
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        status,
        error_message or "",
        html_preview or ""
    ))
    conn.commit()
    conn.close()

def get_email_logs(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM email_logs ORDER BY id DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_rto_records(search=None, limit=100):
    conn = get_connection()
    cursor = conn.cursor()
    if search:
        s = f"%{search.strip()}%"
        cursor.execute('SELECT * FROM rto_registry WHERE plate_number LIKE ? OR owner_name LIKE ? OR email LIKE ? LIMIT ?', (s, s, s, limit))
    else:
        cursor.execute('SELECT * FROM rto_registry ORDER BY registration_date DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def upsert_rto_record(data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO rto_registry (plate_number, owner_name, email, phone, vehicle_model, registration_date, rto_office, puc_valid_until, insurance_valid_until, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(plate_number) DO UPDATE SET
            owner_name = excluded.owner_name,
            email = excluded.email,
            phone = excluded.phone,
            vehicle_model = excluded.vehicle_model,
            rto_office = excluded.rto_office,
            puc_valid_until = excluded.puc_valid_until,
            insurance_valid_until = excluded.insurance_valid_until,
            status = excluded.status
    ''', (
        normalize_plate(data.get("plate_number")),
        data.get("owner_name"),
        data.get("email"),
        data.get("phone"),
        data.get("vehicle_model"),
        data.get("registration_date", datetime.date.today().isoformat()),
        data.get("rto_office", "RTO Division"),
        data.get("puc_valid_until", "2027-12-31"),
        data.get("insurance_valid_until", "2027-12-31"),
        data.get("status", "ACTIVE")
    ))
    conn.commit()
    conn.close()

def get_analytics_stats():
    conn = get_connection()
    cursor = conn.cursor()

    # Total violations
    cursor.execute('SELECT COUNT(*), COALESCE(SUM(fine_amount), 0) FROM violations')
    total_violations, total_fines = cursor.fetchone()

    # Paid vs Pending
    cursor.execute("SELECT COUNT(*) FROM violations WHERE status = 'PAID'")
    paid_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM violations WHERE status = 'PENDING_REVIEW'")
    pending_review = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM violations WHERE status = 'CHALLAN_ISSUED'")
    challans_issued = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM violations WHERE status = 'DISMISSED'")
    dismissed_count = cursor.fetchone()[0]

    # Helmet vs Triple Riding counts
    cursor.execute("SELECT COUNT(*) FROM violations WHERE violation_types LIKE '%NO HELMET%'")
    no_helmet_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM violations WHERE violation_types LIKE '%TRIPLE RIDING%'")
    triple_riding_count = cursor.fetchone()[0]

    # Lane breakdown
    cursor.execute("SELECT lane_id, COUNT(*) FROM violations GROUP BY lane_id")
    lane_rows = cursor.fetchall()
    lane_stats = {r[0]: r[1] for r in lane_rows}

    # Hourly distribution for today
    today = datetime.date.today().isoformat()
    cursor.execute('''
        SELECT substr(time, 1, 2) as hour, COUNT(*) 
        FROM violations 
        WHERE date = ?
        GROUP BY hour
        ORDER BY hour
    ''', (today,))
    hourly_rows = cursor.fetchall()
    hourly_stats = {f"{int(r[0]):02d}:00": r[1] for r in hourly_rows}

    # Recent 5 violations
    cursor.execute('SELECT * FROM violations ORDER BY id DESC LIMIT 5')
    recent = [dict(r) for r in cursor.fetchall()]

    conn.close()

    return {
        "total_violations": total_violations,
        "total_fines": total_fines,
        "paid_count": paid_count,
        "pending_review": pending_review,
        "challans_issued": challans_issued,
        "dismissed_count": dismissed_count,
        "no_helmet_count": no_helmet_count,
        "triple_riding_count": triple_riding_count,
        "lane_stats": lane_stats,
        "hourly_stats": hourly_stats,
        "recent_violations": recent,
        "collection_rate": round((paid_count / total_violations * 100) if total_violations > 0 else 0, 1)
    }

# Initialize on import
init_db()
