"""Tests for Market Gap Analytics and search logging.

Run:  python -m pytest -v
"""

import pandas as pd
import pytest

from core import analytics, db
from core.simulate import clear_simulated, generate_simulated_searches


@pytest.fixture
def pros():
    return pd.DataFrame([
        {"category": "Property Lawyer", "areas_served": "Anna Nagar, Velachery",
         "services_offered": "Title verification, Patta transfer"},
        {"category": "Property Lawyer", "areas_served": "Tambaram",
         "services_offered": "Rental agreement drafting"},
        {"category": "Civil Engineer", "areas_served": "Velachery",
         "services_offered": "Structural stability check, Site inspection"},
    ])


def searches_df(rows):
    cols = ["source", "category", "area", "query_text", "results_count", "top_score", "is_simulated", "searched_at"]
    return pd.DataFrame(rows, columns=cols)


EMPTY_REQUESTS = pd.DataFrame(columns=["category", "area", "service_needed", "notes"])


def test_requests_weigh_more_than_searches(pros):
    s = searches_df([["directory", "Property Lawyer", "Anna Nagar", None, 1, None, 0, "2026-12-01 10:00:00"]])
    r = pd.DataFrame([{"category": "Property Lawyer", "area": "Anna Nagar",
                       "service_needed": "Title verification", "notes": ""}])
    d = analytics.build_demand(s, r)
    assert d.groupby("kind")["weight"].sum().to_dict() == {"request": 3, "search": 1}


def test_simulated_can_be_excluded():
    s = searches_df([["directory", "Broker", "Adyar", None, 0, None, 1, "2026-12-01 10:00:00"]])
    assert analytics.build_demand(s, EMPTY_REQUESTS, include_simulated=False).empty


def test_supply_count_is_area_aware(pros):
    assert analytics.supply_count(pros, "Property Lawyer", "velachery") == 1
    assert analytics.supply_count(pros, "Property Lawyer", "Porur") == 0
    assert analytics.supply_count(pros, "Property Lawyer", None) == 2


def test_gap_table_flags_unserved_area_as_high(pros):
    s = searches_df([["directory", "Property Lawyer", "Porur", None, 0, None, 0, "2026-12-01 10:00:00"]] * 4 +
                    [["directory", "Property Lawyer", "Anna Nagar", None, 1, None, 0, "2026-12-01 10:00:00"]])
    gaps = analytics.supply_demand_table(pros, analytics.build_demand(s, EMPTY_REQUESTS))
    top = gaps.iloc[0]
    assert (top["area"], top["supply"], top["demand"]) == ("Porur", 0, 4)
    assert top["priority"].startswith("High")


def test_kpis(pros):
    s = searches_df([["directory", "Property Lawyer", "Porur", None, 0, None, 0, "2026-12-01 10:00:00"],
                     ["directory", "Property Lawyer", "Anna Nagar", None, 1, None, 0, "2026-12-01 10:00:00"]])
    k = analytics.kpis(s, analytics.build_demand(s, EMPTY_REQUESTS), pros)
    assert k["zero_result_rate"] == 0.5
    assert k["demand_covered"] == 0.5


def test_unmet_needs_detects_service_nobody_offers(pros):
    s = searches_df([
        ["smart_match", "Civil Engineer", "Velachery", "soil testing before construction", 1, 20, 0, "2026-12-01 10:00:00"],
        ["smart_match", "Civil Engineer", "Velachery", "structural stability check", 1, 80, 0, "2026-12-01 10:00:00"],
    ])
    unmet = analytics.unmet_needs(pros, analytics.build_demand(s, EMPTY_REQUESTS))
    flags = dict(zip(unmet["need"], unmet["unmet"]))
    assert flags["soil testing before construction"]
    assert not flags["structural stability check"]
    themes = analytics.unmet_themes(unmet)
    assert "soil" in " ".join(themes["theme"])


def test_recommendations_and_report(pros):
    s = searches_df([["directory", "Property Lawyer", "Porur", None, 0, None, 0, "2026-12-01 10:00:00"]] * 4)
    d = analytics.build_demand(s, EMPTY_REQUESTS)
    k = analytics.kpis(s, d, pros)
    gaps = analytics.supply_demand_table(pros, d)
    recs = analytics.recommendations(gaps, pd.DataFrame(columns=["category", "theme", "mentions"]), k)
    assert any("Porur" in r for r in recs)
    report = analytics.report_markdown(k, gaps, pd.DataFrame(columns=["category", "theme", "mentions"]),
                                       recs, False, "today")
    assert "Market Gap Report" in report and "Porur" in report


def test_log_and_simulate(tmp_path):
    conn = db.get_conn(tmp_path / "t.db")
    db.init_db(conn)
    db.add_professional(conn, {"name": "A", "category": "Broker", "areas_served": "Adyar",
                               "services_offered": "Resale", "record_type": "DEMO"})
    db.log_search(conn, "directory", "Broker", "All", "", 1)
    row = conn.execute("SELECT * FROM search_log").fetchone()
    assert row["area"] is None and row["is_simulated"] == 0      # 'All' stored as no filter
    generate_simulated_searches(conn, n=20)
    assert conn.execute("SELECT COUNT(*) AS n FROM search_log WHERE is_simulated=1").fetchone()["n"] == 20
    clear_simulated(conn)
    assert conn.execute("SELECT COUNT(*) AS n FROM search_log").fetchone()["n"] == 1  # real one kept
