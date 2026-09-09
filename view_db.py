"""
TollGuard AI — SQLite Database Viewer & Inspector
View tables, records, RTO vehicle registries, and e-challans
"""

import sqlite3
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

DB_PATH = Path("data/toll_plaza.db")

def get_db():
    if not DB_PATH.exists():
        print(f"❌ Database not found at {DB_PATH.resolve()}")
        sys.exit(1)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def print_header(title):
    print("\n" + "="*80)
    print(f"  {title.upper()}")
    print("="*80)

def show_summary():
    conn = get_db()
    c = conn.cursor()
    print_header("Toll Plaza Database Overview")
    print(f"  File Location: {DB_PATH.resolve()}")
    print(f"  File Size    : {DB_PATH.stat().st_size:,} bytes")
    print("-"*80)

    tables = ["violations", "rto_registry", "email_logs", "toll_lanes", "system_settings"]
    for t in tables:
        try:
            c.execute(f"SELECT COUNT(*) FROM {t}")
            cnt = c.fetchone()[0]
            print(f"  📁 Table: {t:<20} -> {cnt:>5} records")
        except Exception as e:
            print(f"  📁 Table: {t:<20} -> Error: {e}")
    print("="*80)
    conn.close()

def view_violations():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM violations ORDER BY id DESC")
    rows = c.fetchall()
    print_header(f"Violations & E-Challans Table ({len(rows)} Records)")

    if not rows:
        print("  No violations recorded yet.")
        conn.close()
        return

    print(f"{'Challan No':<18} {'Date & Time':<18} {'Plate No':<12} {'Violations':<22} {'Fine':<7} {'Status':<14} {'Rider Name'}")
    print("-"*105)
    for r in rows:
        dt = f"{r['date']} {r['time'][:5]}"
        print(f"{r['challan_no']:<18} {dt:<18} {r['plate_number']:<12} {r['violation_types']:<22} ₹{r['fine_amount']:<6} {r['status']:<14} {r['rider_name'] or 'N/A'}")
    print("="*105)
    conn.close()

def view_rto():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM rto_registry ORDER BY plate_number ASC")
    rows = c.fetchall()
    print_header(f"RTO Vehicle & Rider Registry ({len(rows)} Records)")

    if not rows:
        print("  No RTO records found.")
        conn.close()
        return

    print(f"{'Plate Number':<14} {'Owner Name':<22} {'Rider Email':<28} {'Phone':<16} {'Vehicle Model'}")
    print("-"*105)
    for r in rows:
        print(f"{r['plate_number']:<14} {r['owner_name']:<22} {r['email']:<28} {r['phone']:<16} {r['vehicle_model']}")
    print("="*105)
    conn.close()

def view_email_logs():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id, challan_no, recipient, sent_at, status, subject FROM email_logs ORDER BY id DESC")
    rows = c.fetchall()
    print_header(f"Email Outbox & Summons Audit Log ({len(rows)} Records)")

    if not rows:
        print("  No emails logged in outbox.")
        conn.close()
        return

    print(f"{'ID':<5} {'Challan No':<18} {'Recipient':<28} {'Dispatched At':<20} {'Status'}")
    print("-"*90)
    for r in rows:
        print(f"{r['id']:<5} {r['challan_no']:<18} {r['recipient']:<28} {r['sent_at']:<20} {r['status']}")
    print("="*90)
    conn.close()

def interactive_menu():
    show_summary()
    while True:
        print("\n  EXPLORE DATABASE:")
        print("  ──────────────────────────────────────────")
        print("  [1] View all Violations & E-Challans")
        print("  [2] View RTO Vehicle & Rider Registry")
        print("  [3] View Email Summons Audit Log")
        print("  [4] Run Custom SQL Query")
        print("  [5] Show Table Schema")
        print("  [0] Exit")
        print("  ──────────────────────────────────────────")
        choice = input("  Enter option (0-5): ").strip()

        if choice == '1':
            view_violations()
        elif choice == '2':
            view_rto()
        elif choice == '3':
            view_email_logs()
        elif choice == '4':
            query = input("\n  Enter SQL Query (e.g. SELECT * FROM violations LIMIT 5): ").strip()
            if query:
                try:
                    conn = get_db()
                    c = conn.cursor()
                    c.execute(query)
                    rows = c.fetchall()
                    if rows:
                        cols = rows[0].keys()
                        print("\n  " + " | ".join(cols))
                        print("  " + "-"*70)
                        for row in rows:
                            print("  " + " | ".join(str(row[k]) for k in cols))
                    else:
                        print("  Query returned 0 rows.")
                    conn.close()
                except Exception as e:
                    print(f"  ❌ SQL Error: {e}")
        elif choice == '5':
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT sql FROM sqlite_master WHERE type='table';")
            print_header("Database Schema DDL")
            for r in c.fetchall():
                if r[0]:
                    print(r[0] + ";\n")
            conn.close()
        elif choice == '0':
            print("\n  Goodbye!\n")
            break
        else:
            print("  ❌ Invalid choice. Enter 0 to 5.")

if __name__ == '__main__':
    interactive_menu()
