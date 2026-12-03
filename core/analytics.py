"""
Market Gap Analytics: what do people want that the directory can't give them?

Inputs (pandas DataFrames)
  pros     - professionals table
  searches - search_log table
  requests - service_requests table

Demand signals
  A search is weak intent (weight 1). A submitted request is strong intent (weight 3).

Outputs
  1. KPIs: searches, zero-result rate, share of demand covered by at least one professional
  2. Supply vs demand per (category, area) with a gap index and a priority label
  3. Unmet needs: described needs that no professional's listed services match well
  4. Themes: most common phrases inside the unmet needs, per category
  5. Plain-English recommendations + a downloadable report
"""

import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.db import normalise_area, split_list

REQUEST_WEIGHT = 3
UNMET_THRESHOLD = 0.20   # best service similarity below this = "not really offered"
EXTRA_STOP_WORDS = {"need", "needs", "want", "looking", "help", "someone", "require", "required",
                    "please", "urgent", "good", "best", "near", "plot", "property", "house", "home"}


# ----------------------------------------------------------------- demand
def build_demand(searches: pd.DataFrame, requests: pd.DataFrame, include_simulated=True) -> pd.DataFrame:
    """One row per demand signal: kind, category, area, text, weight."""
    s = searches.copy()
    if not include_simulated and "is_simulated" in s:
        s = s[s["is_simulated"] == 0]
    s = pd.DataFrame({
        "kind": "search",
        "category": s.get("category"),
        "area": s.get("area"),
        "text": s.get("query_text"),
        "weight": 1,
    })
    r = pd.DataFrame({
        "kind": "request",
        "category": requests.get("category"),
        "area": requests.get("area"),
        "text": (requests.get("service_needed", pd.Series(dtype=str)).fillna("") + " " +
                 requests.get("notes", pd.Series(dtype=str)).fillna("")).str.strip(),
        "weight": REQUEST_WEIGHT,
    })
    demand = pd.concat([s, r], ignore_index=True)
    return demand.dropna(subset=["category"]).reset_index(drop=True)


# ----------------------------------------------------------------- supply
def supply_count(pros: pd.DataFrame, category: str, area: str | None) -> int:
    """How many professionals in this category list this area?"""
    pool = pros[pros["category"] == category]
    if not area:
        return len(pool)
    key = normalise_area(area)
    return int(sum(key in [normalise_area(a) for a in split_list(x)] for x in pool["areas_served"]))


# ----------------------------------------------------------------- KPIs
def kpis(searches: pd.DataFrame, demand: pd.DataFrame, pros: pd.DataFrame, include_simulated=True) -> dict:
    s = searches if include_simulated else searches[searches["is_simulated"] == 0]
    with_area = demand.dropna(subset=["area"])
    covered = [supply_count(pros, c, a) > 0 for c, a in zip(with_area["category"], with_area["area"])]
    covered_weight = with_area["weight"][covered].sum() if len(with_area) else 0
    return {
        "searches": len(s),
        "zero_result_rate": float((s["results_count"] == 0).mean()) if len(s) else 0.0,
        "demand_covered": float(covered_weight / with_area["weight"].sum()) if len(with_area) else 0.0,
        "requests": int((demand["kind"] == "request").sum()),
    }


# ----------------------------------------------------------- supply vs demand
def supply_demand_table(pros: pd.DataFrame, demand: pd.DataFrame) -> pd.DataFrame:
    """Demand and supply for every (category, area) that someone searched or requested."""
    d = demand.dropna(subset=["area"]).copy()
    if d.empty:
        return pd.DataFrame(columns=["category", "area", "demand", "supply", "gap_index", "priority"])
    d["area_key"] = d["area"].map(normalise_area)
    grouped = (d.groupby(["category", "area_key"])
                .agg(area=("area", "first"), demand=("weight", "sum"))
                .reset_index())
    grouped["supply"] = [supply_count(pros, c, a) for c, a in zip(grouped["category"], grouped["area"])]
    # gap index: demand per available professional (+1 avoids dividing by zero)
    grouped["gap_index"] = (grouped["demand"] / (grouped["supply"] + 1)).round(2)

    def priority(row):
        if row["supply"] == 0 and row["demand"] >= 3:
            return "High – no one serves this"
        if row["gap_index"] >= 3:
            return "Medium – under-supplied"
        return "Low"

    grouped["priority"] = grouped.apply(priority, axis=1)
    return (grouped.drop(columns="area_key")
                   .sort_values(["gap_index", "demand"], ascending=False)
                   .reset_index(drop=True))


# ------------------------------------------------------------- unmet needs
def unmet_needs(pros: pd.DataFrame, demand: pd.DataFrame, threshold=UNMET_THRESHOLD) -> pd.DataFrame:
    """For each described need, find the closest listed service in that category.

    Uses the same TF-IDF character n-gram idea as Smart Match. If even the best match is weak,
    the need is 'unmet' – nobody in the directory clearly offers it.
    """
    texts = demand.dropna(subset=["text"])
    texts = texts[texts["text"].str.len() > 3]
    rows = []
    for category, group in texts.groupby("category"):
        services = [s for x in pros.loc[pros["category"] == category, "services_offered"] for s in split_list(x)]
        services = sorted(set(services))
        for _, need in group.iterrows():
            if services:
                vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(services + [need["text"]])
                sims = cosine_similarity(vec.transform([need["text"]]), vec.transform(services)).ravel()
                best = int(sims.argmax())
                best_score, best_service = float(sims[best]), services[best]
            else:
                best_score, best_service = 0.0, "—"
            rows.append({"category": category, "area": need["area"], "need": need["text"],
                         "kind": need["kind"], "weight": need["weight"],
                         "closest_service": best_service, "similarity": round(best_score, 2)})
    out = pd.DataFrame(rows, columns=["category", "area", "need", "kind", "weight", "closest_service", "similarity"])
    out["unmet"] = out["similarity"] < threshold
    return out


def unmet_themes(unmet: pd.DataFrame, top_n=3) -> pd.DataFrame:
    """Most frequent 1–2 word phrases inside unmet needs, per category."""
    data = unmet[unmet["unmet"]]
    rows = []
    stop = list(set(CountVectorizer(stop_words="english").get_stop_words()) | EXTRA_STOP_WORDS)
    for category, group in data.groupby("category"):
        try:
            cv = CountVectorizer(ngram_range=(1, 2), stop_words=stop, min_df=1)
            counts = cv.fit_transform(group["need"]).sum(axis=0).A1
        except ValueError:      # only stop words in the text
            continue
        terms = sorted(zip(cv.get_feature_names_out(), counts), key=lambda t: (-t[1], -len(t[0])))
        chosen = []
        for term, n in terms:
            # skip a phrase that shares a word with one already chosen
            # (e.g. 'land subdivision' after 'subdivision survey') so themes don't repeat
            if any(set(term.split()) & set(c.split()) for c in chosen):
                continue
            chosen.append(term)
            rows.append({"category": category, "theme": term, "mentions": int(n)})
            if len(chosen) == top_n:
                break
    return pd.DataFrame(rows, columns=["category", "theme", "mentions"])


# ---------------------------------------------------------- recommendations
def recommendations(gaps: pd.DataFrame, themes: pd.DataFrame, k: dict, max_items=6) -> list[str]:
    recs = []
    for _, g in gaps[gaps["priority"].str.startswith("High")].head(3).iterrows():
        article = "an" if g["category"][0].lower() in "aeiou" else "a"
        recs.append(f"Recruit {article} **{g['category']}** in **{g['area']}** – demand score {g['demand']} "
                    f"and no professional serves this area.")
    for _, g in gaps[gaps["priority"].str.startswith("Medium")].head(2).iterrows():
        recs.append(f"Add more **{g['category']}** professionals in **{g['area']}** – "
                    f"{g['demand']} demand for {g['supply']} professional(s).")
    if not themes.empty:
        top = themes.sort_values("mentions", ascending=False).head(2)
        for _, t in top.iterrows():
            recs.append(f"Users ask for **'{t['theme']}'** under {t['category']} but no listed service "
                        f"matches well – find professionals who offer it, or ask existing ones to list it.")
    if k["zero_result_rate"] > 0.2:
        recs.append(f"{k['zero_result_rate']:.0%} of searches return nothing – widen coverage or suggest "
                    f"nearby areas when a search is empty.")
    return recs[:max_items] or ["No significant gaps found in the current data."]


def report_markdown(k: dict, gaps: pd.DataFrame, themes: pd.DataFrame, recs: list[str],
                    include_simulated: bool, generated_on: str) -> str:
    """A short analyst report the business could read without opening the app."""
    lines = [
        "# PurityProp Services – Market Gap Report",
        f"_Generated {generated_on}. Simulated demo traffic "
        f"{'INCLUDED – figures are illustrative' if include_simulated else 'excluded'}._",
        "",
        "## Key numbers",
        f"- Searches: {k['searches']}",
        f"- Service requests: {k['requests']}",
        f"- Searches with zero results: {k['zero_result_rate']:.0%}",
        f"- Demand covered by at least one professional: {k['demand_covered']:.0%}",
        "",
        "## Recommendations",
        *[f"{i}. {r.replace('**', '')}" for i, r in enumerate(recs, 1)],
        "",
        "## Biggest supply–demand gaps",
        "| Category | Area | Demand | Supply | Gap index | Priority |",
        "|---|---|---|---|---|---|",
        *[f"| {r.category} | {r.area} | {r.demand} | {r.supply} | {r.gap_index} | {r.priority} |"
          for r in gaps.head(10).itertuples()],
        "",
        "## Unmet need themes",
        *[f"- {r.category}: '{r.theme}' ({r.mentions} mentions)" for r in themes.itertuples()],
        "",
        "Method: searches weight 1, requests weight 3. Gap index = demand ÷ (supply + 1). "
        f"A need is unmet when its best TF-IDF similarity to any listed service is below {UNMET_THRESHOLD}.",
    ]
    return "\n".join(lines)
