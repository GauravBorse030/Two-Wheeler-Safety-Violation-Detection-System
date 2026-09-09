"""
Toll Plaza Traffic Violation & E-Challan Enforcement System
Automated E-Challan & Email Notification Dispatcher
"""

import smtplib
import os
import datetime
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from core.config import config
from core.database import log_email, mark_email_sent

def generate_echallan_html(violation):
    challan_no = violation.get("challan_no", "ECH-PENDING")
    plate = violation.get("plate_number", "UNCLEAR")
    rider_name = violation.get("rider_name", "Vehicle Owner / Rider")
    model = violation.get("vehicle_model", "Two-Wheeler")
    location = violation.get("location", config.TOLL_LOCATION)
    lane_name = violation.get("lane_name", violation.get("lane_id", "Lane 01"))
    date_str = violation.get("date", datetime.date.today().isoformat())
    time_str = violation.get("time", datetime.datetime.now().strftime("%H:%M:%S"))
    fine_amount = violation.get("fine_amount", 1000)
    raw_violations = violation.get("violation_types", "TRAFFIC OFFENSE")
    v_list = [v.strip() for v in raw_violations.split(",") if v.strip()]

    # Generate itemized violation rows
    violation_rows = ""
    for v in v_list:
        meta = config.FINES.get(v, {"amount": 1000, "section": "M.V. Act", "description": "Traffic Infraction"})
        violation_rows += f"""
        <tr style="border-bottom: 1px solid #e2e8f0;">
            <td style="padding: 12px 16px; font-weight: 600; color: #1e293b;">
                <span style="color: #dc2626;">⚠</span> {v}
            </td>
            <td style="padding: 12px 16px; color: #475569; font-size: 13px;">
                {meta['section']}<br><span style="color: #64748b; font-size: 12px;">{meta['description']}</span>
            </td>
            <td style="padding: 12px 16px; text-align: right; font-weight: 700; color: #dc2626;">
                ₹{meta['amount']:,}
            </td>
        </tr>
        """

    due_date = (datetime.date.today() + datetime.timedelta(days=15)).strftime("%d %b %Y")

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>E-Challan Notice - {challan_no}</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f1f5f9; margin: 0; padding: 24px; color: #1e293b;">
    <div style="max-width: 650px; margin: 0 auto; background: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.08); border: 1px solid #e2e8f0;">
        
        <!-- Official Header -->
        <div style="background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%); padding: 28px 24px; text-align: center; color: #ffffff;">
            <div style="font-size: 12px; letter-spacing: 2px; text-transform: uppercase; color: #93c5fd; margin-bottom: 6px;">
                NATIONAL HIGHWAYS SURVEILLANCE & TRAFFIC ENFORCEMENT
            </div>
            <h1 style="margin: 0; font-size: 22px; font-weight: 800; letter-spacing: 0.5px;">
                E-CHALLAN STATUTORY NOTICE
            </h1>
            <div style="font-size: 13px; color: #cbd5e1; margin-top: 4px;">
                {location}
            </div>
            <div style="display: inline-block; margin-top: 14px; background: rgba(220, 38, 38, 0.25); border: 1px solid #ef4444; border-radius: 6px; padding: 6px 14px; font-size: 13px; font-weight: 700; color: #fecaca;">
                SUMMONS NO: {challan_no}
            </div>
        </div>

        <!-- Body Content -->
        <div style="padding: 28px 24px;">
            <p style="font-size: 15px; line-height: 1.6; margin-top: 0;">
                Dear <strong>{rider_name}</strong>,
            </p>
            <p style="font-size: 14px; line-height: 1.6; color: #334155;">
                This notice is to officially inform you that a traffic violation committed by two-wheeler vehicle 
                <strong style="color: #1e3a8a; background: #e0f2fe; padding: 2px 6px; border-radius: 4px;">{plate}</strong> 
                was automatically captured and recorded by the AI Toll Enforcement Cameras at <strong>{location}</strong> ({lane_name}).
            </p>

            <!-- Vehicle & Citation Details Grid -->
            <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; margin: 20px 0;">
                <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
                    <tr>
                        <td style="padding: 6px 0; color: #64748b; width: 40%;">Vehicle Plate No:</td>
                        <td style="padding: 6px 0; font-weight: 700; color: #0f172a; font-family: monospace; font-size: 15px;">{plate}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: #64748b;">Vehicle Model:</td>
                        <td style="padding: 6px 0; font-weight: 600; color: #0f172a;">{model}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: #64748b;">Date & Time:</td>
                        <td style="padding: 6px 0; font-weight: 600; color: #0f172a;">{date_str} at {time_str}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: #64748b;">Monitoring Point:</td>
                        <td style="padding: 6px 0; font-weight: 600; color: #0f172a;">{location} ({lane_name})</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 0; color: #64748b;">Payment Due Date:</td>
                        <td style="padding: 6px 0; font-weight: 700; color: #dc2626;">{due_date} (15 Days)</td>
                    </tr>
                </table>
            </div>

            <!-- Itemized Fines -->
            <h3 style="font-size: 15px; margin: 24px 0 10px 0; color: #0f172a;">Recorded Offense & Penalty Schedule</h3>
            <table style="width: 100%; border-collapse: collapse; font-size: 13px; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden;">
                <thead>
                    <tr style="background: #f1f5f9; text-align: left; color: #475569; font-size: 12px; text-transform: uppercase;">
                        <th style="padding: 10px 16px;">Violation</th>
                        <th style="padding: 10px 16px;">Statutory Section</th>
                        <th style="padding: 10px 16px; text-align: right;">Fine</th>
                    </tr>
                </thead>
                <tbody>
                    {violation_rows}
                    <tr style="background: #fef2f2; border-top: 2px solid #fca5a5;">
                        <td colspan="2" style="padding: 14px 16px; font-weight: 700; font-size: 14px; color: #991b1b;">
                            TOTAL PENALTY AMOUNT:
                        </td>
                        <td style="padding: 14px 16px; text-align: right; font-weight: 800; font-size: 18px; color: #b91c1c;">
                            ₹{fine_amount:,}
                        </td>
                    </tr>
                </tbody>
            </table>

            <!-- Photographic Evidence Section -->
            <div style="margin-top: 24px;">
                <h3 style="font-size: 15px; margin-bottom: 8px; color: #0f172a;">Photographic Evidence Captured</h3>
                <p style="font-size: 12px; color: #64748b; margin-top: 0;">
                    Automated snapshot with AI bounding box recognition and license plate OCR verification:
                </p>
                <div style="text-align: center; background: #000000; border-radius: 8px; overflow: hidden; border: 2px solid #cbd5e1;">
                    <img src="cid:violation_evidence" alt="Violation Evidence Snapshot" style="max-width: 100%; height: auto; display: block; margin: 0 auto;">
                </div>
            </div>

            <!-- Payment & Appeal Notice -->
            <div style="margin-top: 28px; padding: 18px; background: #eff6ff; border-left: 4px solid #3b82f6; border-radius: 4px;">
                <h4 style="margin: 0 0 6px 0; color: #1d4ed8; font-size: 14px;">How to Pay or Appeal</h4>
                <p style="margin: 0 0 12px 0; font-size: 13px; color: #1e40af; line-height: 1.5;">
                    Please remit payment within 15 days via the Official e-Challan Parivahan Portal or visit the nearest Toll Plaza Enforcement Counter. Failure to comply may attract proceedings under Section 190 of the Motor Vehicles Act.
                </p>
                <div style="text-align: center; margin-top: 12px;">
                    <a href="https://echallan.parivahan.gov.in" target="_blank" style="display: inline-block; background: #2563eb; color: #ffffff; text-decoration: none; padding: 10px 24px; font-size: 14px; font-weight: 700; border-radius: 6px; box-shadow: 0 4px 6px -1px rgba(37, 99, 235, 0.3);">
                        Pay E-Challan Online Now
                    </a>
                </div>
            </div>

            <!-- Footer Notes -->
            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #e2e8f0; font-size: 12px; color: #94a3b8; text-align: center; line-height: 1.5;">
                <p style="margin: 0;">
                    This is an automatically generated statutory summons issued by the Automated Toll Enforcement System.<br>
                    Jurisdiction: {config.POLICE_JURISDICTION} | Highway Authority: {config.OPERATOR_NAME}
                </p>
            </div>
        </div>
    </div>
</body>
</html>
"""
    return html

def send_violation_email(violation, custom_receiver=None):
    challan_no = violation.get("challan_no", "ECH-PENDING")
    plate = violation.get("plate_number", "UNCLEAR")
    location = violation.get("location", config.TOLL_LOCATION)
    
    # Recipient hierarchy: custom_receiver -> rider_email -> fallback test email
    recipient = custom_receiver or violation.get("rider_email") or config.DEFAULT_TEST_EMAIL
    if not recipient or "@" not in recipient:
        recipient = config.DEFAULT_TEST_EMAIL

    subject = f"🚨 E-CHALLAN NOTICE [{challan_no}]: Traffic Violation Captured at {location} (Vehicle: {plate})"
    html_content = generate_echallan_html(violation)

    # Check if real email sending is disabled or missing credentials
    use_live_smtp = config.ENABLE_EMAIL and bool(config.EMAIL_PASSWORD and config.EMAIL_PASSWORD.strip())

    if not use_live_smtp:
        # In mock / audit mode: record cleanly into email_logs for officer review in the dashboard
        log_email(
            challan_no=challan_no,
            recipient=recipient,
            subject=subject,
            status="STORED_IN_OUTBOX",
            error_message="SMTP credentials not configured. Saved in local outbox for review.",
            html_preview=html_content
        )
        mark_email_sent(challan_no, sent=1)
        print(f"📬 [OUTBOX SAVED] E-Challan {challan_no} dispatched to {recipient} (Viewable in Dashboard Outbox)")
        return {
            "success": True,
            "status": "STORED_IN_OUTBOX",
            "recipient": recipient,
            "message": f"E-Challan saved to Dashboard Outbox for {recipient}."
        }

    # Live SMTP Dispatch
    try:
        msg = MIMEMultipart('related')
        msg['From'] = f"Toll Plaza Enforcement <{config.EMAIL_SENDER}>"
        msg['To'] = recipient
        msg['Subject'] = subject

        # Attach HTML
        msg_alternative = MIMEMultipart('alternative')
        msg.attach(msg_alternative)
        msg_alternative.attach(MIMEText(html_content, 'html'))

        # Attach Image as inline CID
        image_path = violation.get("image_path")
        if image_path and os.path.exists(image_path):
            with open(image_path, 'rb') as f:
                img_data = f.read()
                img = MIMEImage(img_data)
                img.add_header('Content-ID', '<violation_evidence>')
                img.add_header('Content-Disposition', 'inline', filename="evidence.jpg")
                msg.attach(img)

        # Connect to SMTP server
        if config.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=15)
        else:
            server = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15)
            server.starttls()

        server.login(config.EMAIL_SENDER, config.EMAIL_PASSWORD)
        server.sendmail(config.EMAIL_SENDER, [recipient], msg.as_string())
        server.quit()

        log_email(
            challan_no=challan_no,
            recipient=recipient,
            subject=subject,
            status="DELIVERED",
            error_message="",
            html_preview=html_content
        )
        mark_email_sent(challan_no, sent=1)
        print(f"📧 [SMTP DELIVERED] E-Challan {challan_no} successfully emailed to {recipient}")
        return {
            "success": True,
            "status": "DELIVERED",
            "recipient": recipient,
            "message": f"Email successfully delivered to {recipient}."
        }

    except Exception as e:
        err_msg = str(e)
        print(f"⚠️  Email delivery error to {recipient}: {err_msg}")
        # Always preserve in email_logs so the violation record is never lost
        log_email(
            challan_no=challan_no,
            recipient=recipient,
            subject=subject,
            status="FAILED",
            error_message=err_msg,
            html_preview=html_content
        )
        return {
            "success": False,
            "status": "FAILED",
            "recipient": recipient,
            "message": f"SMTP delivery failed: {err_msg}"
        }

def send_test_email(to_email):
    test_violation = {
        "challan_no": "ECH-TEST-0001",
        "plate_number": "MH12AB1234",
        "rider_name": "Test Verification Rider",
        "vehicle_model": "Yamaha FZ-S FI 150cc",
        "location": config.TOLL_LOCATION,
        "lane_name": "Lane 01 - Two-Wheeler Priority",
        "date": datetime.date.today().isoformat(),
        "time": datetime.datetime.now().strftime("%H:%M:%S"),
        "fine_amount": 2000,
        "violation_types": "NO HELMET, TRIPLE RIDING",
    }
    return send_violation_email(test_violation, custom_receiver=to_email)
