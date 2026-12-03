"""
Smart matching: rank professionals for a user's need, and EXPLAIN why.

The directory filter answers "who is in category X and area Y?".
Matching answers "who best fits what I actually described?" — e.g.
"need patta transfer and EC check for plot" should rank a lawyer who lists
"patta transfer, encumbrance certificate" above one who only lists "divorce".

Score (0-100) is a transparent weighted sum — no ratings or reviews are invented:

    50%  area fit        1.0 exact area served, else 0
    40%  service fit     TF-IDF cosine similarity between the user's text and the
                         professional's services list (character n-grams, so it
                         tolerates small spelling differences like 'surveyer')
    10%  data freshness  1.0 if source checked in last 90 days, decays to 0 at 365 days;
                         DEMO records get 0 (we don't know they're current)

Only professionals in the requested category are scored.
"""

from datetime import date, datetime

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.db import normalise_area, split_list

WEIGHTS = {"area": 0.5, "service": 0.4, "freshness": 0.1}


def freshness_score(date_checked: str | None, record_type: str, today: date | None = None) -> float:
    if record_type == "DEMO" or not date_checked:
        return 0.0
    try:
        checked = datetime.strptime(date_checked, "%Y-%m-%d").date()
    except ValueError:
        return 0.0
    age = ((today or date.today()) - checked).days
    if age <= 90:
        return 1.0
    if age >= 365:
        return 0.0
    return round(1 - (age - 90) / (365 - 90), 3)


def _matched_terms(query: str, services: str) -> list[str]:
    """Which of the professional's listed services share a word with the query (for the explanation)."""
    q_words = {w for w in query.lower().replace(",", " ").split() if len(w) > 2}
    hits = []
    for service in split_list(services):
        if q_words & set(service.lower().split()):
            hits.append(service)
    return hits


def rank_professionals(professionals, category: str, area: str, need_text: str, today=None):
    """Return a list of dicts sorted by score (highest first), each with a 'reasons' list."""
    pool = [p for p in professionals if p["category"] == category]
    if not pool:
        return []

    query = (need_text or "").strip()
    if query:
        docs = [p["services_offered"] for p in pool]
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
        matrix = vec.fit_transform(docs + [query])
        sims = cosine_similarity(matrix[-1], matrix[:-1]).ravel()
    else:
        sims = [0.0] * len(pool)

    results = []
    for pro, sim in zip(pool, sims):
        served = [normalise_area(a) for a in split_list(pro["areas_served"])]
        area_fit = 1.0 if area and normalise_area(area) in served else 0.0
        fresh = freshness_score(pro["date_checked"], pro["record_type"], today)
        score = 100 * (WEIGHTS["area"] * area_fit + WEIGHTS["service"] * float(sim) + WEIGHTS["freshness"] * fresh)

        reasons = []
        reasons.append(f"Serves {area}" if area_fit else f"Does not list {area} as an area served")
        terms = _matched_terms(query, pro["services_offered"]) if query else []
        if terms:
            reasons.append("Matches your need: " + ", ".join(terms))
        elif query:
            reasons.append(f"Service similarity {sim:.0%}")
        if pro["record_type"] == "DEMO":
            reasons.append("DEMO profile (not a real business)")
        else:
            reasons.append(f"Source checked on {pro['date_checked']}")

        results.append({
            "professional": pro,
            "score": round(score, 1),
            "area_fit": area_fit,
            "service_fit": round(float(sim), 3),
            "freshness": fresh,
            "reasons": reasons,          # English sentences (used in tests / logs)
            "matched_terms": terms,      # raw facts, so the UI can word the explanation itself
        })

    results.sort(key=lambda r: (r["score"], r["professional"]["record_type"] == "REAL"), reverse=True)
    return results
