import re

import streamlit as st

from core import db
from texts import cat, t
from ui_common import get_conn

conn = get_conn()

# ---------------------------------------------------------------- hero
st.markdown(
    f"<div class='pp-hero'><h1>{t('home.hero_title')}</h1><p>{t('home.hero_text')}</p></div>",
    unsafe_allow_html=True,
)
a, b, c = st.columns(3)
a.page_link("pages/find.py", label=t("home.cta_find"))
b.page_link("pages/match.py", label=t("home.cta_match"))
c.page_link("pages/track.py", label=t("home.cta_track"))

# ---------------------------------------------------------------- numbers
real = conn.execute("SELECT COUNT(*) AS n FROM professionals WHERE record_type='REAL'").fetchone()["n"]
reqs = conn.execute("SELECT COUNT(*) AS n FROM service_requests").fetchone()["n"]
m1, m2, m3 = st.columns(3)
m1.metric(t("home.metric_real"), real)
m2.metric(t("home.metric_areas"), len(db.all_areas(conn)))
m3.metric(t("home.metric_requests"), reqs)

# ---------------------------------------------------------------- browse by category
st.subheader(t("home.browse_by"))
counts = {r["category"]: r["n"] for r in conn.execute(
    "SELECT category, COUNT(*) AS n FROM professionals GROUP BY category")}
cols = st.columns(4)
for i, name in enumerate(db.CATEGORIES):
    with cols[i % 4].container(border=True):
        st.markdown(f"**{cat(name)}**")
        st.caption(t("home.count_pros", n=counts.get(name, 0)))
        if st.button(t("home.cta_find"), key=f"cat_{i}", width="stretch"):
            st.session_state["find_category"] = name   # pre-selects the filter on the Find page
            st.switch_page("pages/find.py")

# ---------------------------------------------------------------- how it works
st.subheader(t("home.how"))
for i, col in enumerate(st.columns(3), 1):
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t(f"home.step{i}"))   # **bold** -> <b>bold</b> inside HTML
    col.markdown(
        f"<div class='pp-step'><div class='pp-step-num'>{i}</div><div>{text}</div></div>",
        unsafe_allow_html=True,
    )

st.divider()
st.caption(t("home.footer"))
