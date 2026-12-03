from datetime import date

import pandas as pd
import streamlit as st

from core import db
from texts import cat, t
from ui_common import get_conn

conn = get_conn()
st.title(t("manage.title"))
st.warning(t("manage.warning"))

pros = db.list_professionals(conn)
choice = st.selectbox(
    t("manage.record"), [None] + pros,
    format_func=lambda p: t("manage.add_new") if p is None else t("manage.edit", name=p["name"]),
)
cur = dict(choice) if choice else {}

# st.form: nothing is saved until "Save record" is pressed
with st.form("pro_form"):
    c1, c2 = st.columns(2)
    name = c1.text_input(t("manage.name"), cur.get("name", ""))
    category = c2.selectbox(
        t("common.category") + " *", db.CATEGORIES, format_func=cat,
        index=db.CATEGORIES.index(cur["category"]) if cur.get("category") in db.CATEGORIES else 0,
    )
    areas = st.text_input(t("manage.areas"), cur.get("areas_served", ""))
    services = st.text_area(t("manage.services"), cur.get("services_offered", ""))
    c3, c4, c5 = st.columns(3)
    phone = c3.text_input(t("manage.phone"), cur.get("phone") or "")
    email = c4.text_input(t("manage.email"), cur.get("email") or "")
    website = c5.text_input(t("manage.website"), cur.get("website") or "")
    address = st.text_input(t("manage.address"), cur.get("address") or "")

    st.markdown(f"**{t('manage.source_section')}**")
    c6, c7, c8 = st.columns(3)
    record_type = c6.radio(t("manage.record_type"), db.RECORD_TYPES, horizontal=True,
                           index=db.RECORD_TYPES.index(cur.get("record_type", "REAL")))
    checked = cur.get("date_checked")
    date_checked = c7.date_input(t("manage.date_checked"),
                                 value=date.fromisoformat(checked) if checked else date.today())
    check_options = ["Checked from public source", "Shared with permission", "Needs re-check"]
    check_status = c8.selectbox(
        t("manage.check_status"), check_options,
        index=check_options.index(cur["check_status"]) if cur.get("check_status") in check_options else 0,
    )
    source = st.text_input(t("manage.source"), cur.get("source") or "")

    saved = st.form_submit_button(t("manage.save"), type="primary")

if saved:
    data = dict(name=name, category=category, areas_served=areas, services_offered=services, phone=phone,
                email=email, website=website, address=address, record_type=record_type, source=source,
                date_checked=None if record_type == "DEMO" else f"{date_checked:%Y-%m-%d}",
                check_status=check_status)
    try:
        if choice:
            db.update_professional(conn, choice["id"], data)
            st.toast(t("manage.updated"))
        else:
            db.add_professional(conn, data)
            st.toast(t("manage.added"))
        st.rerun()
    except ValueError as e:
        st.error(str(e))

st.divider()
st.markdown(f"#### {t('manage.all')}")
df = pd.DataFrame(db.list_professionals(conn))
if not df.empty:
    st.dataframe(df.drop(columns=["created_at"]), hide_index=True, width="stretch")
    st.download_button(t("manage.download"), df.to_csv(index=False), "professionals_export.csv", "text/csv")
