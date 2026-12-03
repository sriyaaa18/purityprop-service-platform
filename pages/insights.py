from datetime import date

import pandas as pd
import streamlit as st

from core.db import query_df
from core.matching import freshness_score
from texts import t
from ui_common import get_conn

conn = get_conn()

st.title(t("ins.title"))

reqs = query_df(conn, "SELECT * FROM service_requests")
pros = query_df(conn, "SELECT * FROM professionals")
hist = query_df(conn, "SELECT * FROM status_history")

# ------------------------------------------------------------ booking funnel
st.markdown(f"#### {t('ins.workflow')}")
total = len(reqs)
confirmed = int((reqs["status"] == "Confirmed").sum()) if total else 0
cancelled = int((reqs["status"] == "Cancelled").sum()) if total else 0
pending = int((reqs["status"] == "Requested").sum()) if total else 0

# Response time = first time a professional acted on a request
resp = hist[hist["changed_by"] == "professional"].groupby("request_id")["changed_at"].min()
if total and len(resp):
    created = reqs.set_index("id")["created_at"]
    hours = (pd.to_datetime(resp) - pd.to_datetime(created.loc[resp.index])).dt.total_seconds() / 3600
    avg_resp = f"{hours.mean():.1f} h"
else:
    avg_resp = "—"

c1, c2, c3, c4 = st.columns(4)
c1.metric(t("ins.requests"), total)
c2.metric(t("ins.confirmed"), confirmed, t("ins.of_requests", pct=f"{confirmed / total:.0%}") if total else None, delta_color="off")
c3.metric(t("ins.waiting"), pending)
c4.metric(t("ins.avg_resp"), avg_resp)

if total:
    a, b = st.columns(2)
    a.markdown(f"**{t('ins.by_category')}**")
    a.bar_chart(reqs["category"].value_counts())
    b.markdown(f"**{t('ins.by_area')}**")
    b.bar_chart(reqs["area"].value_counts())
    st.markdown(f"**{t('ins.by_status')}**")
    st.bar_chart(reqs["status"].value_counts())
else:
    st.info(t("ins.no_requests"))

# ------------------------------------------------------------ supply vs demand
st.markdown(f"#### {t('ins.coverage')}")
if total:
    rows = []
    for (cat, area), n in reqs.groupby(["category", "area"]).size().items():
        supply = pros[(pros["category"] == cat) &
                      pros["areas_served"].str.lower().str.contains(area.lower(), regex=False)]
        rows.append({"Category": cat, "Area": area, "Requests": n, "Professionals available": len(supply)})
    st.dataframe(pd.DataFrame(rows).sort_values("Requests", ascending=False), hide_index=True)

# ------------------------------------------------------------ data quality
st.markdown(f"#### {t('ins.quality')}")
pros["freshness"] = [freshness_score(d, t) for d, t in zip(pros["date_checked"], pros["record_type"])]
real = pros[pros["record_type"] == "REAL"]
c1, c2, c3 = st.columns(3)
c1.metric(t("ins.real"), len(real))
c2.metric(t("ins.demo"), int((pros["record_type"] == "DEMO").sum()))
stale = real[real["freshness"] < 1.0]
c3.metric(t("ins.stale"), len(stale))
missing_contact = real[real[["phone", "email", "website"]].replace("", pd.NA).isna().all(axis=1)]
if len(missing_contact):
    st.warning(t("ins.no_contact", n=len(missing_contact)))
st.dataframe(
    pros[["name", "category", "record_type", "source", "date_checked", "check_status"]],
    hide_index=True, width="stretch",
)
st.caption(f"Report generated {date.today():%d %b %Y}")
