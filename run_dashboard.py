"""
TollGuard AI — Toll Plaza Traffic Violation System Launcher
"""

import os
import sys
import webbrowser
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.config import config
from core.database import init_db

def main():
    print("\n" + "="*65)
    print("   🚦 TOLLGUARD AI — TRAFFIC VIOLATION CONTROL CENTER")
    print("="*65)
    print(f"  📍 Plaza Location : {config.TOLL_LOCATION}")
    print(f"  🧠 YOLOv8 Model   : {config.MODEL_PATH}")
    print(f"  💾 Database       : {config.DB_PATH}")
    print(f"  📧 Email Service  : {'Enabled (SMTP)' if config.EMAIL_PASSWORD else 'Enabled (Outbox Audit Mode)'}")
    print("="*65)

    if not os.path.exists(config.MODEL_PATH):
        print(f"\n⚠️  WARNING: Model not found at {config.MODEL_PATH}")
        print("   Please place your best.pt file inside the models/ folder.")
    else:
        print(f"✅ Model verified: {os.path.basename(config.MODEL_PATH)} ({os.path.getsize(config.MODEL_PATH):,} bytes)")

    print("\n📦 Initializing Database & RTO Registry...")
    init_db()
    print("✅ System Ready!")

    print("\n🌐 Starting Toll Plaza Web Server on http://127.0.0.1:8000")
    print("   Control Room URL: http://localhost:8000")
    print("   Press CTRL+C to stop server.\n")

    import uvicorn
    uvicorn.run("web.app:app", host="0.0.0.0", port=8000, reload=False)

if __name__ == '__main__':
    main()
