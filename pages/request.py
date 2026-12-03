from datetime import date, datetime, time, timedelta

import streamlit as st

from core import db
from core.booking import BookingError, create_request
from texts import cat, t
from ui_common import get_conn, record_badge, show_status_for_user

conn = get_conn()
st.title(t("req.title"))

pros = db.list_professionals(conn)
if not pros:
    st.warning(t("req.empty"))
    st.stop()

ids = [p["id"] for p in pros]
pre = st.session_state.get("selected_pro_id")
pro = st.selectbox(
    t("req.professional"), pros,
    index=ids.index(pre) if pre in ids else 0,
    format_func=lambda p: f"{p['name']} — {cat(p['category'])}" + (" (DEMO)" if p["record_type"] == "DEMO" else ""),
)
st.markdown(record_badge(pro))

services = db.split_list(pro["services_offered"])
areas = db.split_list(pro["areas_served"])

with st.container(border=True):
    c1, c2 = st.columns(2)
    # Users can only request services the professional actually lists (or "Other")
    service = c1.selectbox(t("req.service"), services + ["__other__"],
                           format_func=lambda s: t("req.other") if s == "__other__" else s)
    area = c2.selectbox(t("req.your_area"), areas)

    st.markdown(f"**{t('req.when')}**")
    slots = db.list_slots(conn, pro["id"], only_free=True, from_dt=datetime.now().strftime("%Y-%m-%d %H:%M"))
    mode = st.radio(
        t("req.mode_label"), ["slot", "pref"], horizontal=True,
        format_func=lambda m: t("req.mode_slot") if m == "slot" else t("req.mode_pref"),
        disabled=not slots, index=0 if slots else 1,
    )
    slot = None
    if slots and mode == "slot":
        slot = st.selectbox(
            t("req.slots"), slots,
            format_func=lambda s: datetime.strptime(s["slot_start"], "%Y-%m-%d %H:%M").strftime("%a %d %b %Y, %I:%M %p"),
        )
    else:
        d1, d2 = st.columns(2)
        pref_date = d1.date_input(t("req.pref_date"), min_value=date.today() + timedelta(days=1))
        pref_time = d2.time_input(t("req.pref_time"), value=time(11, 0), step=timedelta(minutes=30))

    notes = st.text_area(t("req.notes"), placeholder=t("req.notes_ph"))
    c3, c4 = st.columns(2)
    name = c3.text_input(t("req.name"))
    contact = c4.text_input(t("req.contact"))

    submitted = st.button(t("req.submit"), type="primary")

if submitted:
    try:
        result = create_request(
            conn,
            professional_id=pro["id"],
            customer_name=name,
            customer_contact=contact,
            service_needed="Other" if service == "__other__" else service,
            area=area,
            slot_id=slot["id"] if slot else None,
            preferred_datetime=None if slot else f"{pref_date:%Y-%m-%d} {pref_time:%H:%M}",
            notes=notes,
        )
    except BookingError as e:
        st.error(str(e))
    else:
        st.success(t("req.success", code=result["ref_code"]))
        show_status_for_user("Requested")
        st.page_link("pages/track.py", label=t("nav.track"))
