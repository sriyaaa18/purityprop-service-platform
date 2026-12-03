"""
Automated tests for the four things the brief asks to test:
professional search, service requests, appointment booking and status updates.

Run:  python -m pytest -v
"""

from datetime import date, datetime, timedelta

import pytest

from core import db
from core.booking import BookingError, change_status, create_request, get_request_by_ref, history
from core.matching import freshness_score, rank_professionals

TOMORROW = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")


def pro(name, category, areas, services, record_type="DEMO", **kw):
    base = dict(name=name, category=category, areas_served=areas, services_offered=services,
                record_type=record_type, source=kw.pop("source", "test"), date_checked=kw.pop("date_checked", None),
                check_status="Checked from public source")
    base.update(kw)
    return base


@pytest.fixture
def conn(tmp_path):
    c = db.get_conn(tmp_path / "test.db")
    db.init_db(c)
    db.add_professional(c, pro("Lawyer A", "Property Lawyer", "Anna Nagar, Velachery",
                               "Title verification, Patta transfer, Encumbrance certificate check"))
    db.add_professional(c, pro("Lawyer B", "Property Lawyer", "Tambaram",
                               "Rental agreement drafting, Will and inheritance"))
    db.add_professional(c, pro("Surveyor C", "Land Surveyor", "Anna Nagar", "Boundary survey, Plot measurement"))
    return c


def new_request(conn, pro_id=1, when=f"{TOMORROW} 11:00", slot_id=None):
    return create_request(conn, professional_id=pro_id, customer_name="Ravi", customer_contact="ravi@example.com",
                          service_needed="Title verification", area="Anna Nagar",
                          preferred_datetime=when, slot_id=slot_id, notes="Plot purchase")


# ------------------------------------------------------------ search
class TestSearch:
    def test_filter_by_category_and_area(self, conn):
        names = [p["name"] for p in db.list_professionals(conn, category="Property Lawyer", area="Anna Nagar")]
        assert names == ["Lawyer A"]

    def test_area_match_ignores_case_and_spaces(self, conn):
        assert len(db.list_professionals(conn, area="  anna   NAGAR ")) == 2

    def test_keyword_search(self, conn):
        assert [p["name"] for p in db.list_professionals(conn, keyword="patta")] == ["Lawyer A"]

    def test_no_results(self, conn):
        assert db.list_professionals(conn, category="Architect") == []

    def test_real_record_requires_source_and_date(self, conn):
        with pytest.raises(ValueError, match="source"):
            db.add_professional(conn, pro("X", "Broker", "Adyar", "Resale", record_type="REAL", source=""))
        with pytest.raises(ValueError, match="date"):
            db.add_professional(conn, pro("X", "Broker", "Adyar", "Resale", record_type="REAL", source="https://x"))

    def test_demo_records_are_always_labelled(self, conn):
        pid = db.add_professional(conn, pro("D", "Broker", "Adyar", "Resale"))
        assert db.get_professional(conn, pid)["check_status"] == "Demo profile - not a real business"

    def test_update_record(self, conn):
        data = dict(db.get_professional(conn, 2))
        data["areas_served"] = "Tambaram, Adyar"
        db.update_professional(conn, 2, data)
        assert [p["name"] for p in db.list_professionals(conn, area="Adyar")] == ["Lawyer B"]


# ------------------------------------------------------------ requests
class TestRequests:
    def test_new_request_is_requested_not_confirmed(self, conn):
        r = new_request(conn)
        row = get_request_by_ref(conn, r["ref_code"], "ravi@example.com")
        assert row["status"] == "Requested"
        assert row["appointment_datetime"] is None  # a request is NOT an appointment

    def test_lookup_needs_matching_contact(self, conn):
        r = new_request(conn)
        assert get_request_by_ref(conn, r["ref_code"], "someone@else.com") is None

    def test_past_time_rejected(self, conn):
        with pytest.raises(BookingError, match="future"):
            new_request(conn, when="2020-01-01 10:00")

    def test_missing_fields_rejected(self, conn):
        with pytest.raises(BookingError):
            create_request(conn, professional_id=1, customer_name="", customer_contact="x",
                           service_needed="y", area="z", preferred_datetime=f"{TOMORROW} 10:00")

    def test_slot_from_other_professional_rejected(self, conn):
        slot = db.add_slot(conn, 2, f"{TOMORROW} 10:00")
        with pytest.raises(BookingError, match="does not belong"):
            new_request(conn, pro_id=1, slot_id=slot)


# ------------------------------------------------------------ booking + status
class TestBookingStatus:
    def test_confirm_sets_appointment_and_books_slot(self, conn):
        slot = db.add_slot(conn, 1, f"{TOMORROW} 10:00")
        r = new_request(conn, slot_id=slot)
        change_status(conn, r["id"], "Confirmed", by="professional")
        row = get_request_by_ref(conn, r["ref_code"], "ravi@example.com")
        assert row["status"] == "Confirmed"
        assert row["appointment_datetime"] == f"{TOMORROW} 10:00"
        assert db.list_slots(conn, 1, only_free=True) == []

    def test_no_double_booking(self, conn):
        a = new_request(conn, when=f"{TOMORROW} 10:00")
        b = new_request(conn, when=f"{TOMORROW} 10:00")
        change_status(conn, a["id"], "Confirmed", by="professional")
        with pytest.raises(BookingError, match="Double booking"):
            change_status(conn, b["id"], "Confirmed", by="professional")

    def test_reschedule_then_user_accepts(self, conn):
        r = new_request(conn)
        new_time = f"{TOMORROW} 16:00"
        change_status(conn, r["id"], "Rescheduled", by="professional", new_datetime=new_time, note="Busy at 11")
        change_status(conn, r["id"], "Confirmed", by="user")
        row = get_request_by_ref(conn, r["ref_code"], "ravi@example.com")
        assert (row["status"], row["appointment_datetime"]) == ("Confirmed", new_time)

    def test_reschedule_needs_new_time(self, conn):
        r = new_request(conn)
        with pytest.raises(BookingError, match="new date"):
            change_status(conn, r["id"], "Rescheduled", by="professional")

    def test_reschedule_releases_slot(self, conn):
        slot = db.add_slot(conn, 1, f"{TOMORROW} 10:00")
        r = new_request(conn, slot_id=slot)
        change_status(conn, r["id"], "Confirmed", by="professional")
        change_status(conn, r["id"], "Rescheduled", by="professional", new_datetime=f"{TOMORROW} 17:00")
        assert len(db.list_slots(conn, 1, only_free=True)) == 1

    def test_cancel_frees_slot(self, conn):
        slot = db.add_slot(conn, 1, f"{TOMORROW} 10:00")
        r = new_request(conn, slot_id=slot)
        change_status(conn, r["id"], "Confirmed", by="professional")
        change_status(conn, r["id"], "Cancelled", by="user")
        assert len(db.list_slots(conn, 1, only_free=True)) == 1

    def test_user_cannot_confirm_own_request(self, conn):
        r = new_request(conn)
        with pytest.raises(BookingError, match="cannot"):
            change_status(conn, r["id"], "Confirmed", by="user")

    def test_cancelled_is_final(self, conn):
        r = new_request(conn)
        change_status(conn, r["id"], "Cancelled", by="professional")
        with pytest.raises(BookingError):
            change_status(conn, r["id"], "Confirmed", by="professional")

    def test_every_change_is_logged(self, conn):
        r = new_request(conn)
        change_status(conn, r["id"], "Confirmed", by="professional")
        change_status(conn, r["id"], "Cancelled", by="user")
        assert [h["new_status"] for h in history(conn, r["id"])] == ["Requested", "Confirmed", "Cancelled"]


# ------------------------------------------------------------ matching
class TestMatching:
    def test_service_text_ranks_right_lawyer_first(self, conn):
        ranked = rank_professionals(db.list_professionals(conn), "Property Lawyer", "Anna Nagar",
                                    "need patta transfer and title check for a plot")
        assert ranked[0]["professional"]["name"] == "Lawyer A"
        assert ranked[0]["score"] > ranked[1]["score"]

    def test_only_requested_category_is_ranked(self, conn):
        ranked = rank_professionals(db.list_professionals(conn), "Land Surveyor", "Anna Nagar", "")
        assert [r["professional"]["name"] for r in ranked] == ["Surveyor C"]

    def test_freshness(self):
        today = date(2026, 12, 1)
        assert freshness_score("2026-11-20", "REAL", today) == 1.0
        assert freshness_score("2025-01-01", "REAL", today) == 0.0
        assert freshness_score("2026-11-20", "DEMO", today) == 0.0
