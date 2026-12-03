"""
Database layer (SQLite).

Everything that touches the database lives here, so the Streamlit pages never
write SQL directly. This keeps the UI simple and makes the logic testable.

Tables
------
professionals      - the directory (real records + clearly labelled DEMO records)
availability_slots - time slots a professional has opened for booking
service_requests   - a user's request; starts as 'Requested' (NOT an appointment yet)
status_history     - audit trail: every status change, who made it and when
"""

import sqlite3
from datetime import datetime
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "purityprop.db"

CATEGORIES = [
    "Property Lawyer",
    "Land Surveyor",
    "Architect",
    "Civil Engineer",
    "Broker",
    "Builder / Contractor",
    "Interior Designer",
]

RECORD_TYPES = ["REAL", "DEMO"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS professionals (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT NOT NULL,
    category         TEXT NOT NULL,
    areas_served     TEXT NOT NULL,          -- comma separated, e.g. "Anna Nagar, Velachery"
    services_offered TEXT NOT NULL,          -- comma separated list of services
    phone            TEXT,                   -- only PUBLIC business numbers, never invented
    email            TEXT,
    website          TEXT,
    address          TEXT,
    record_type      TEXT NOT NULL CHECK (record_type IN ('REAL', 'DEMO')),
    source           TEXT,                   -- URL or description of where data came from
    date_checked     TEXT,                   -- YYYY-MM-DD the source was last checked
    check_status     TEXT NOT NULL,          -- e.g. 'Checked from public source'
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS availability_slots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    professional_id INTEGER NOT NULL REFERENCES professionals(id) ON DELETE CASCADE,
    slot_start      TEXT NOT NULL,           -- ISO 'YYYY-MM-DD HH:MM'
    is_booked       INTEGER NOT NULL DEFAULT 0,
    UNIQUE (professional_id, slot_start)
);

CREATE TABLE IF NOT EXISTS service_requests (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_code           TEXT NOT NULL UNIQUE, -- shown to the user to track the request
    professional_id    INTEGER NOT NULL REFERENCES professionals(id),
    customer_name      TEXT NOT NULL,
    customer_contact   TEXT NOT NULL,
    category           TEXT NOT NULL,
    service_needed     TEXT NOT NULL,
    area               TEXT NOT NULL,
    preferred_datetime TEXT NOT NULL,        -- what the user asked for
    slot_id            INTEGER REFERENCES availability_slots(id),
    appointment_datetime TEXT,               -- set only when Confirmed / Rescheduled
    notes              TEXT,
    status             TEXT NOT NULL,
    professional_note  TEXT,
    created_at         TEXT NOT NULL,
    updated_at         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS status_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id  INTEGER NOT NULL REFERENCES service_requests(id) ON DELETE CASCADE,
    old_status  TEXT,
    new_status  TEXT NOT NULL,
    changed_by  TEXT NOT NULL,               -- 'user' or 'professional'
    note        TEXT,
    changed_at  TEXT NOT NULL
);

-- Every search is a demand signal, even if the user never books.
CREATE TABLE IF NOT EXISTS search_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source        TEXT NOT NULL,             -- 'directory' or 'smart_match'
    category      TEXT,
    area          TEXT,
    query_text    TEXT,                      -- keyword or described need
    results_count INTEGER NOT NULL,
    top_score     REAL,                      -- best Smart Match score, if any
    is_simulated  INTEGER NOT NULL DEFAULT 0, -- 1 = generated demo traffic, never mixed silently
    searched_at   TEXT NOT NULL
);
"""


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_conn(db_path=None) -> sqlite3.Connection:
    """Open a connection with dict-like rows and foreign keys switched on."""
    path = Path(db_path or DEFAULT_DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    # Return each row as a plain dict (easy to use in Streamlit widgets and pandas)
    conn.row_factory = lambda cursor, row: {col[0]: row[i] for i, col in enumerate(cursor.description)}
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


# ---------------------------------------------------------------- helpers
def split_list(text: str) -> list[str]:
    """'Anna Nagar,  velachery ,' -> ['Anna Nagar', 'velachery']"""
    return [p.strip() for p in (text or "").split(",") if p.strip()]


def normalise_area(area: str) -> str:
    """Case/space-insensitive key so 'anna nagar' matches 'Anna  Nagar'."""
    return " ".join((area or "").lower().split())


# ---------------------------------------------------------- professionals
PRO_FIELDS = [
    "name", "category", "areas_served", "services_offered", "phone", "email",
    "website", "address", "record_type", "source", "date_checked", "check_status",
]


def validate_professional(data: dict) -> list[str]:
    """Return a list of problems (empty list = valid)."""
    errors = []
    for field in ("name", "category", "areas_served", "services_offered"):
        if not str(data.get(field) or "").strip():
            errors.append(f"'{field}' is required.")
    if data.get("category") and data["category"] not in CATEGORIES:
        errors.append(f"Unknown category '{data['category']}'.")
    if data.get("record_type") not in RECORD_TYPES:
        errors.append("record_type must be REAL or DEMO.")
    # Safeguard from the brief: a REAL record must be traceable.
    if data.get("record_type") == "REAL":
        if not str(data.get("source") or "").strip():
            errors.append("REAL records need a source (URL or description).")
        if not str(data.get("date_checked") or "").strip():
            errors.append("REAL records need the date the source was checked.")
    return errors


def add_professional(conn, data: dict) -> int:
    errors = validate_professional(data)
    if errors:
        raise ValueError(" ".join(errors))
    row = {f: (str(data.get(f)).strip() if data.get(f) is not None else None) for f in PRO_FIELDS}
    if row["record_type"] == "DEMO":
        row["check_status"] = "Demo profile - not a real business"
    ts = now_str()
    cur = conn.execute(
        f"INSERT INTO professionals ({', '.join(PRO_FIELDS)}, created_at, updated_at) "
        f"VALUES ({', '.join('?' * len(PRO_FIELDS))}, ?, ?)",
        [row[f] for f in PRO_FIELDS] + [ts, ts],
    )
    conn.commit()
    return cur.lastrowid


def update_professional(conn, pro_id: int, data: dict) -> None:
    errors = validate_professional(data)
    if errors:
        raise ValueError(" ".join(errors))
    row = {f: (str(data.get(f)).strip() if data.get(f) is not None else None) for f in PRO_FIELDS}
    if row["record_type"] == "DEMO":
        row["check_status"] = "Demo profile - not a real business"
    sets = ", ".join(f"{f} = ?" for f in PRO_FIELDS)
    conn.execute(
        f"UPDATE professionals SET {sets}, updated_at = ? WHERE id = ?",
        [row[f] for f in PRO_FIELDS] + [now_str(), pro_id],
    )
    conn.commit()


def get_professional(conn, pro_id: int):
    return conn.execute("SELECT * FROM professionals WHERE id = ?", (pro_id,)).fetchone()


def list_professionals(conn, category=None, area=None, keyword=None, include_demo=True):
    """Directory search. Area matching is case-insensitive on each listed area."""
    rows = conn.execute("SELECT * FROM professionals ORDER BY record_type DESC, name").fetchall()
    out = []
    for r in rows:
        if category and category != "All" and r["category"] != category:
            continue
        if area and area != "All":
            served = [normalise_area(a) for a in split_list(r["areas_served"])]
            if normalise_area(area) not in served:
                continue
        if keyword:
            blob = f"{r['name']} {r['services_offered']}".lower()
            if keyword.lower().strip() not in blob:
                continue
        if not include_demo and r["record_type"] == "DEMO":
            continue
        out.append(r)
    return out


def all_areas(conn) -> list[str]:
    seen = {}
    for r in conn.execute("SELECT areas_served FROM professionals"):
        for a in split_list(r["areas_served"]):
            seen.setdefault(normalise_area(a), a)   # keep first spelling for display
    return sorted(seen.values(), key=str.lower)


# ------------------------------------------------------------------ slots
def add_slot(conn, professional_id: int, slot_start: str) -> int:
    datetime.strptime(slot_start, "%Y-%m-%d %H:%M")  # raises if badly formatted
    cur = conn.execute(
        "INSERT OR IGNORE INTO availability_slots (professional_id, slot_start) VALUES (?, ?)",
        (professional_id, slot_start),
    )
    conn.commit()
    return cur.lastrowid


def list_slots(conn, professional_id: int, only_free=True, from_dt: str | None = None):
    sql = "SELECT * FROM availability_slots WHERE professional_id = ?"
    params = [professional_id]
    if only_free:
        sql += " AND is_booked = 0"
    if from_dt:
        sql += " AND slot_start >= ?"
        params.append(from_dt)
    return conn.execute(sql + " ORDER BY slot_start", params).fetchall()


def delete_slot(conn, slot_id: int) -> None:
    conn.execute("DELETE FROM availability_slots WHERE id = ? AND is_booked = 0", (slot_id,))
    conn.commit()


def query_df(conn, sql: str, params=()):
    """Run a SELECT and return a pandas DataFrame (keeps column names even when empty)."""
    import pandas as pd
    cur = conn.execute(sql, params)
    cols = [c[0] for c in cur.description]
    return pd.DataFrame(cur.fetchall(), columns=cols)


# ------------------------------------------------------------- search log
def log_search(conn, source, category, area, query_text, results_count, top_score=None,
               is_simulated=False, searched_at=None) -> None:
    """Record one search so we can analyse demand later (see core/analytics.py)."""
    conn.execute(
        "INSERT INTO search_log (source, category, area, query_text, results_count, top_score, "
        "is_simulated, searched_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (source, None if category in (None, "All") else category,
         None if area in (None, "All") else area, (query_text or "").strip() or None,
         int(results_count), top_score, int(bool(is_simulated)), searched_at or now_str()),
    )
    conn.commit()
