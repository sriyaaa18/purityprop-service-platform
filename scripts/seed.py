"""
Build a fresh database from the CSV files.

    python scripts/seed.py            # keeps existing DB if present
    python scripts/seed.py --reset    # deletes and rebuilds

Loads:
  data/real_professionals.csv  - REAL records you collected (with source + date checked)
  data/demo_professionals.csv  - clearly labelled DEMO records
and opens sample availability slots (weekdays 10:00, 12:00, 15:00 for the next 14 days).
"""

import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import db  # noqa: E402


def load_csv(conn, path: Path) -> int:
    if not path.exists():
        return 0
    count = 0
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not (row.get("name") or "").strip():
                continue
            try:
                db.add_professional(conn, row)
                count += 1
            except ValueError as e:
                print(f"  ! skipped '{row.get('name')}': {e}")
    return count


def open_sample_slots(conn, days=14, times=("10:00", "12:00", "15:00")):
    start = datetime.now().date() + timedelta(days=1)
    for pro in conn.execute("SELECT id FROM professionals"):
        for d in range(days):
            day = start + timedelta(days=d)
            if day.weekday() >= 5:  # skip Saturday/Sunday
                continue
            for t in times:
                db.add_slot(conn, pro["id"], f"{day:%Y-%m-%d} {t}")


def main():
    if "--reset" in sys.argv and db.DEFAULT_DB_PATH.exists():
        db.DEFAULT_DB_PATH.unlink()
    conn = db.get_conn()
    db.init_db(conn)
    if conn.execute("SELECT COUNT(*) AS n FROM professionals").fetchone()["n"]:
        print("Database already has data. Use --reset to rebuild.")
        return
    real = load_csv(conn, ROOT / "data" / "real_professionals.csv")
    demo = load_csv(conn, ROOT / "data" / "demo_professionals.csv")
    open_sample_slots(conn)
    print(f"Loaded {real} REAL and {demo} DEMO professionals into {db.DEFAULT_DB_PATH}")


if __name__ == "__main__":
    main()
