"""
Service-request and appointment workflow.

Key idea (from the brief): a REQUEST is not an APPOINTMENT.
A request is saved as 'Requested'. It only becomes an appointment when the
professional moves it to 'Confirmed'.

Status rules (a small state machine):

    Requested  --(professional)--> Confirmed | Rescheduled | Cancelled
    Rescheduled --(professional)--> Confirmed | Rescheduled | Cancelled
    Rescheduled --(user accepts)--> Confirmed
    Confirmed  --(professional)--> Rescheduled | Cancelled
    any open status --(user)-----> Cancelled
    Cancelled is final.

'Rescheduled' means: the professional proposed a NEW time. The user can accept it
(-> Confirmed) or cancel.
"""

import secrets
import string
from datetime import datetime

from core.db import get_professional, now_str

STATUSES = ["Requested", "Confirmed", "Rescheduled", "Cancelled"]

PROFESSIONAL_TRANSITIONS = {
    "Requested": {"Confirmed", "Rescheduled", "Cancelled"},
    "Rescheduled": {"Confirmed", "Rescheduled", "Cancelled"},
    "Confirmed": {"Rescheduled", "Cancelled"},
    "Cancelled": set(),
}

USER_TRANSITIONS = {
    "Requested": {"Cancelled"},
    "Rescheduled": {"Confirmed", "Cancelled"},  # accept the new time, or cancel
    "Confirmed": {"Cancelled"},
    "Cancelled": set(),
}

ACTIVE_APPOINTMENT_STATUSES = ("Confirmed", "Rescheduled")
DT_FMT = "%Y-%m-%d %H:%M"


class BookingError(ValueError):
    """Raised when a booking action breaks a rule (shown to the user as a message)."""


def _parse_dt(value: str) -> datetime:
    try:
        return datetime.strptime(value, DT_FMT)
    except (TypeError, ValueError):
        raise BookingError(f"Date/time must look like 2026-12-20 10:30 (got '{value}').")


def _new_ref_code(conn) -> str:
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "PP-" + "".join(secrets.choice(alphabet) for _ in range(6))
        if not conn.execute("SELECT 1 FROM service_requests WHERE ref_code = ?", (code,)).fetchone():
            return code


def _log(conn, request_id, old, new, by, note=None):
    conn.execute(
        "INSERT INTO status_history (request_id, old_status, new_status, changed_by, note, changed_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (request_id, old, new, by, note, now_str()),
    )


def has_conflict(conn, professional_id: int, when: str, exclude_request_id=None) -> bool:
    """True if the professional already has a Confirmed/Rescheduled appointment at that time."""
    sql = (
        "SELECT 1 FROM service_requests WHERE professional_id = ? AND appointment_datetime = ? "
        "AND status IN ('Confirmed', 'Rescheduled')"
    )
    params = [professional_id, when]
    if exclude_request_id is not None:
        sql += " AND id != ?"
        params.append(exclude_request_id)
    return conn.execute(sql, params).fetchone() is not None


# ------------------------------------------------------------ create
def create_request(conn, *, professional_id, customer_name, customer_contact, service_needed,
                   area, preferred_datetime=None, slot_id=None, notes="", now=None) -> dict:
    """Save a new request with status 'Requested'. Returns {'id', 'ref_code'}.

    The user either picks one of the professional's open slots (slot_id) or types a
    preferred date/time. Either way, nothing is confirmed yet.
    """
    pro = get_professional(conn, professional_id)
    if pro is None:
        raise BookingError("Professional not found.")
    for label, value in [("Your name", customer_name), ("Contact", customer_contact),
                         ("Service needed", service_needed), ("Area", area)]:
        if not str(value or "").strip():
            raise BookingError(f"{label} is required.")

    if slot_id is not None:
        slot = conn.execute("SELECT * FROM availability_slots WHERE id = ?", (slot_id,)).fetchone()
        if slot is None or slot["professional_id"] != professional_id:
            raise BookingError("That slot does not belong to this professional.")
        if slot["is_booked"]:
            raise BookingError("Sorry, that slot has just been booked. Please pick another.")
        preferred_datetime = slot["slot_start"]

    when = _parse_dt(preferred_datetime)
    if when < (now or datetime.now()):
        raise BookingError("Preferred date/time must be in the future.")

    ts = now_str()
    ref = _new_ref_code(conn)
    cur = conn.execute(
        """INSERT INTO service_requests
           (ref_code, professional_id, customer_name, customer_contact, category, service_needed,
            area, preferred_datetime, slot_id, notes, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Requested', ?, ?)""",
        (ref, professional_id, customer_name.strip(), customer_contact.strip(), pro["category"],
         service_needed.strip(), area.strip(), preferred_datetime, slot_id, (notes or "").strip(), ts, ts),
    )
    _log(conn, cur.lastrowid, None, "Requested", "user", "Request submitted")
    conn.commit()
    return {"id": cur.lastrowid, "ref_code": ref}


# ------------------------------------------------------------ update
def change_status(conn, request_id: int, new_status: str, *, by: str,
                  new_datetime: str | None = None, note: str | None = None) -> None:
    """Move a request to a new status, enforcing the rules above.

    by          'professional' or 'user'
    new_datetime required when the professional reschedules
    """
    req = conn.execute("SELECT * FROM service_requests WHERE id = ?", (request_id,)).fetchone()
    if req is None:
        raise BookingError("Request not found.")
    old = req["status"]
    rules = PROFESSIONAL_TRANSITIONS if by == "professional" else USER_TRANSITIONS
    if new_status not in rules.get(old, set()):
        raise BookingError(f"A {by} cannot change a request from '{old}' to '{new_status}'.")

    appointment = req["appointment_datetime"]
    slot_id = req["slot_id"]

    if new_status == "Confirmed":
        # Confirm at the rescheduled time if there is one, otherwise at the requested time.
        appointment = appointment or req["preferred_datetime"]
        if has_conflict(conn, req["professional_id"], appointment, exclude_request_id=request_id):
            raise BookingError(f"Double booking: there is already an appointment at {appointment}.")
        if slot_id:
            conn.execute("UPDATE availability_slots SET is_booked = 1 WHERE id = ?", (slot_id,))

    elif new_status == "Rescheduled":
        if not new_datetime:
            raise BookingError("Please give the new date/time when rescheduling.")
        if _parse_dt(new_datetime) < datetime.now():
            raise BookingError("The new date/time must be in the future.")
        if has_conflict(conn, req["professional_id"], new_datetime, exclude_request_id=request_id):
            raise BookingError(f"Double booking: there is already an appointment at {new_datetime}.")
        if slot_id:  # release the old slot – the new time is outside the slot list
            conn.execute("UPDATE availability_slots SET is_booked = 0 WHERE id = ?", (slot_id,))
            slot_id = None
        appointment = new_datetime

    elif new_status == "Cancelled":
        if slot_id:
            conn.execute("UPDATE availability_slots SET is_booked = 0 WHERE id = ?", (slot_id,))
        appointment = None

    conn.execute(
        """UPDATE service_requests
           SET status = ?, appointment_datetime = ?, slot_id = ?,
               professional_note = COALESCE(?, professional_note), updated_at = ?
           WHERE id = ?""",
        (new_status, appointment, slot_id, note if by == "professional" else None, now_str(), request_id),
    )
    _log(conn, request_id, old, new_status, by, note or (f"New time: {new_datetime}" if new_datetime else None))
    conn.commit()


# ------------------------------------------------------------ queries
def get_request_by_ref(conn, ref_code: str, contact: str):
    """User-side lookup: needs both the reference code and the contact used."""
    return conn.execute(
        """SELECT r.*, p.name AS professional_name FROM service_requests r
           JOIN professionals p ON p.id = r.professional_id
           WHERE r.ref_code = ? AND r.customer_contact = ?""",
        (ref_code.strip().upper(), contact.strip()),
    ).fetchone()


def list_requests(conn, professional_id=None, status=None):
    sql = """SELECT r.*, p.name AS professional_name FROM service_requests r
             JOIN professionals p ON p.id = r.professional_id WHERE 1=1"""
    params = []
    if professional_id:
        sql += " AND r.professional_id = ?"
        params.append(professional_id)
    if status and status != "All":
        sql += " AND r.status = ?"
        params.append(status)
    return conn.execute(sql + " ORDER BY r.created_at DESC", params).fetchall()


def history(conn, request_id: int):
    return conn.execute(
        "SELECT * FROM status_history WHERE request_id = ? ORDER BY id", (request_id,)
    ).fetchall()


def user_label(status: str) -> str:
    """Wording shown to the user so a request is never mistaken for an appointment."""
    return {
        "Requested": "Request sent - NOT yet confirmed. Waiting for the professional.",
        "Confirmed": "Appointment CONFIRMED by the professional.",
        "Rescheduled": "The professional proposed a NEW time. Please accept or cancel.",
        "Cancelled": "Cancelled.",
    }.get(status, status)
