from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from core import analytics
from core.db import query_df
from core.simulate import clear_simulated, generate_simulated_searches
from texts import t
from ui_common import get_conn

conn = get_conn()

st.title(t("gaps.title"))
st.caption(t("gaps.caption"))

# ---------------------------------------------------------------- data controls
real_searches = conn.execute("SELECT COUNT(*) AS n FROM search_log WHERE is_simulated = 0").fetchone()["n"]
sim_searches = conn.execute("SELECT COUNT(*) AS n FROM search_log WHERE is_simulated = 1").fetchone()["n"]

with st.expander(t("gaps.data_source", real=real_searches, sim=sim_searches), expanded=not (real_searches or sim_searches)):
    st.write(t("gaps.sim_help"))
    a, b = st.columns(2)
    if a.button(t("gaps.generate"), type="primary"):
        generate_simulated_searches(conn)
        st.rerun()
    if b.button(t("gaps.delete")):
        clear_simulated(conn)
        st.rerun()

include_sim = st.toggle(t("gaps.include_sim"), value=sim_searches > 0)
if include_sim and sim_searches:
    st.warning(t("gaps.sim_warning"))

pros = query_df(conn, "SELECT * FROM professionals")
searches = query_df(conn, "SELECT * FROM search_log")
requests = query_df(conn, "SELECT * FROM service_requests")

demand = analytics.build_demand(searches, requests, include_simulated=include_sim)
if demand.empty:
    st.info(t("gaps.empty"))
    st.stop()

k = analytics.kpis(searches, demand, pros, include_simulated=include_sim)
gaps = analytics.supply_demand_table(pros, demand)
unmet = analytics.unmet_needs(pros, demand)
themes = analytics.unmet_themes(unmet)
recs = analytics.recommendations(gaps, themes, k)

# ---------------------------------------------------------------- KPIs
c1, c2, c3, c4 = st.columns(4)
c1.metric(t("gaps.k_searches"), k["searches"])
c2.metric(t("gaps.k_requests"), k["requests"])
c3.metric(t("gaps.k_zero"), f"{k['zero_result_rate']:.0%}", help="Searches where no professional was found")
c4.metric(t("gaps.k_covered"), f"{k['demand_covered']:.0%}", help="Share of weighted demand where at least one professional serves the area")

# ---------------------------------------------------------------- recommendations
st.markdown(f"### {t('gaps.next')}")
for r in recs:
    st.markdown(f"- {r}")

# ---------------------------------------------------------------- heatmap
st.markdown(f"### {t('gaps.heatmap')}")
st.caption(t("gaps.heatmap_cap"))
if not gaps.empty:
    heat = gaps.assign(label=gaps["demand"].astype(str) + " / " + gaps["supply"].astype(str))
    base = alt.Chart(heat).encode(
        x=alt.X("area:N", title="Area", sort="ascending"),
        y=alt.Y("category:N", title=None),
        tooltip=["category", "area", "demand", "supply", "gap_index", "priority"],
    )
    chart = base.mark_rect().encode(
        color=alt.Color("gap_index:Q", title="Gap index", scale=alt.Scale(scheme="orangered"))
    ) + base.mark_text(fontSize=11).encode(
        text="label:N",
        color=alt.condition(alt.datum.gap_index > 4, alt.value("white"), alt.value("black")),
    )
    st.altair_chart(chart.properties(height=320), width="stretch")
    st.dataframe(gaps, hide_index=True, width="stretch")

# ---------------------------------------------------------------- unmet needs
st.markdown(f"### {t('gaps.unmet')}")
st.caption(t("gaps.unmet_cap", threshold=analytics.UNMET_THRESHOLD))
left, right = st.columns([1, 1])
with left:
    if themes.empty:
        st.success(t("gaps.all_met"))
    else:
        st.altair_chart(
            alt.Chart(themes).mark_bar().encode(
                x=alt.X("mentions:Q", title="Mentions"),
                y=alt.Y("theme:N", sort="-x", title=None),
                color=alt.Color("category:N", title="Category"),
                tooltip=["category", "theme", "mentions"],
            ).properties(height=300),
            width="stretch",
        )
with right:
    top_unmet = (unmet[unmet["unmet"]]
                 .groupby(["category", "need", "closest_service", "similarity"], as_index=False)["weight"].sum()
                 .rename(columns={"weight": "demand"})
                 .sort_values("demand", ascending=False))
    st.dataframe(top_unmet.head(15), hide_index=True, width="stretch")

# ---------------------------------------------------------------- trend
st.markdown(f"### {t('gaps.trend')}")
s = searches if include_sim else searches[searches["is_simulated"] == 0]
if not s.empty:
    s = s.assign(day=pd.to_datetime(s["searched_at"]).dt.date)
    trend = s.groupby(["day", "source"]).size().reset_index(name="searches")
    st.altair_chart(
        alt.Chart(trend).mark_line(point=True).encode(
            x=alt.X("day:T", title=None), y=alt.Y("searches:Q", title="Searches"),
            color=alt.Color("source:N", title="Source"),
        ).properties(height=250),
        width="stretch",
    )

# ---------------------------------------------------------------- export
st.markdown(f"### {t('gaps.export')}")
report = analytics.report_markdown(k, gaps, themes, recs, include_sim, datetime.now().strftime("%d %b %Y %H:%M"))
a, b = st.columns(2)
a.download_button(t("gaps.dl_report"), report, "market_gap_report.md", "text/markdown")
b.download_button(t("gaps.dl_csv"), gaps.to_csv(index=False), "supply_demand_gaps.csv", "text/csv")
with st.expander(t("gaps.preview")):
    st.markdown(report)
