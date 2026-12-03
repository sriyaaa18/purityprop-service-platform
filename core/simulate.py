"""
Simulated demand for DEMO purposes only.

A brand-new local app has no real search history, so the Market Gaps page would be empty.
This generates realistic-looking searches, every one stored with is_simulated = 1, so:
  - the analytics can be demonstrated,
  - the page can always EXCLUDE them with one toggle,
  - they can be deleted with one click.
They are never shown as real users and never create bookings.

Each simulated search is run through the REAL search/matching code, so results_count and
top_score are what the app would actually return.
"""

import random
from datetime import datetime, timedelta

from core import db
from core.matching import rank_professionals

# Needs people might describe. Some match listed services, some deliberately don't
# (e.g. 'soil testing', 'RERA complaint') so the gap analysis has something to find.
NEEDS = {
    "Property Lawyer": ["title verification for plot", "patta transfer", "sale deed drafting",
                        "RERA complaint against builder", "property tax name transfer",
                        "DTCP approval check before buying", "encumbrance certificate check"],
    "Land Surveyor": ["boundary survey", "plot measurement", "land subdivision survey",
                      "drone survey of farm land", "FMB sketch"],
    "Architect": ["house design 2BHK", "building plan approval drawings", "green building design",
                  "3D elevation", "commercial building design"],
    "Civil Engineer": ["structural stability check", "soil testing before construction",
                       "waterproofing inspection", "site inspection", "estimate and BOQ"],
    "Broker": ["rental search 2BHK", "resale flat", "NRI property management", "commercial leasing"],
    "Builder / Contractor": ["independent house construction", "renovation", "villa construction",
                             "compound wall"],
    "Interior Designer": ["modular kitchen", "wardrobe design", "home automation", "full home interiors"],
}
EXTRA_AREAS = ["Porur", "Guindy", "Medavakkam"]  # areas nobody in the demo data serves


def generate_simulated_searches(conn, n=150, seed=42, days=30) -> int:
    rng = random.Random(seed)           # fixed seed = same data every time (reproducible)
    pros = db.list_professionals(conn)
    areas = db.all_areas(conn) + EXTRA_AREAS
    start = datetime.now() - timedelta(days=days)
    categories = list(NEEDS)
    weights = [3, 2, 2, 2, 3, 2, 2]     # lawyers and brokers searched a bit more often

    for _ in range(n):
        category = rng.choices(categories, weights)[0]
        area = rng.choice(areas)
        need = rng.choice(NEEDS[category])
        when = (start + timedelta(minutes=rng.randint(0, days * 24 * 60))).strftime("%Y-%m-%d %H:%M:%S")
        if rng.random() < 0.5:
            results = db.list_professionals(conn, category=category, area=area)
            db.log_search(conn, "directory", category, area, None, len(results),
                          is_simulated=True, searched_at=when)
        else:
            ranked = rank_professionals(pros, category, area, need)
            in_area = [r for r in ranked if r["area_fit"]]
            db.log_search(conn, "smart_match", category, area, need, len(in_area),
                          top_score=ranked[0]["score"] if ranked else None,
                          is_simulated=True, searched_at=when)
    return n


def clear_simulated(conn) -> int:
    cur = conn.execute("DELETE FROM search_log WHERE is_simulated = 1")
    conn.commit()
    return cur.rowcount
