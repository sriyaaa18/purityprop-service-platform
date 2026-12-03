from datetime import date, datetime, time, timedelta

import streamlit as st

from core import db
from core.booking import PROFESSIONAL_TRANSITIONS, STATUSES, BookingError, change_status, history, list_requests
from texts import cat, status, t
from ui_common import get_conn, status_badge

conn = get_conn()
st.title(t("portal.title"))
st.caption(t("portal.caption"))

pros = db.list_professionals(conn)
pro = st.selectbox(t("portal.acting"), pros, format_func=lambda p: f"{p['name']} — {cat(p['category'])}")

tab_req, tab_slots = st.tabs([t("portal.tab_requests"), t("portal.tab_slots")])

# ------------------------------------------------------------------ requests
with tab_req:
    status_filter = st.segmented_control(
        t("portal.show"), ["All"] + STATUSES, default="All",
        format_func=lambda s: t("common.all") if s == "All" else status(s),
    )
    reqs = list_requests(conn, professional_id=pro["id"], status=status_filter or "All")
    counts = {s: 0 for s in STATUSES}
    for r in list_requests(conn, professional_id=pro["id"]):
        counts[r["status"]] += 1
    st.write("  ".join(f"{status_badge(s)} {n}" for s, n in counts.items()))

    if not reqs:
        st.info(t("portal.none"))

    for r in reqs:
        title = f"{r['ref_code']} · {r['customer_name']} · {r['service_needed']} · {status(r['status'])}"
        with st.expander(title, expanded=r["status"] == "Requested"):
            c1, c2 = st.columns(2)
            c1.markdown(
                f"**{t('portal.customer')}:** {r['customer_name']} ({r['customer_contact']})  \n"
                f"**{t('track.service')}:** {r['service_needed']}  \n**{t('common.area')}:** {r['area']}  \n"
                f"**{t('portal.notes')}:** {r['notes'] or t('common.none')}"
            )
            c2.markdown(
                f"**{t('portal.requested_time')}:** {r['preferred_datetime']}"
                + (f" {t('portal.from_slot')}" if r["slot_id"] else "")
                + f"  \n**{t('track.appointment')}:** {r['appointment_datetime'] or t('common.none')}  \n"
                f"**Status:** {status_badge(r['status'])}"
            )

            # Only offer moves that are allowed from the current status (see core/booking.py)
            allowed = [s for s in STATUSES if s in PROFESSIONAL_TRANSITIONS[r["status"]]]
            if allowed:
                action = st.radio(t("portal.update"), allowed, horizontal=True, key=f"a_{r['id']}", format_func=status)
                new_dt = None
                if action == "Rescheduled":
                    d1, d2 = st.columns(2)
                    nd = d1.date_input(t("portal.new_date"), min_value=date.today() + timedelta(days=1), key=f"d_{r['id']}")
                    nt = d2.time_input(t("portal.new_time"), value=time(11, 0), step=timedelta(minutes=30), key=f"t_{r['id']}")
                    new_dt = f"{nd:%Y-%m-%d} {nt:%H:%M}"
                note = st.text_input(t("portal.message"), key=f"n_{r['id']}")
                if st.button(t("common.save"), key=f"s_{r['id']}", type="primary"):
                    try:
                        change_status(conn, r["id"], action, by="professional", new_datetime=new_dt, note=note or None)
                        st.toast(f"{r['ref_code']} → {status(action)}")
                        st.rerun()
                    except BookingError as e:
                        st.error(str(e))

            st.markdown(f"**{t('portal.history')}**")
            for h in history(conn, r["id"]):
                st.caption(f"{h['changed_at']} — {status(h['old_status']) if h['old_status'] else '•'} → "
                           f"{status(h['new_status'])} {t('track.by', who=t('who.' + h['changed_by']))}"
                           f"{' — ' + h['note'] if h['note'] else ''}")

# ------------------------------------------------------------------ slots
with tab_slots:
    st.markdown(t("portal.slots_help"))
    c1, c2, c3 = st.columns([2, 2, 1])
    sd = c1.date_input(t("portal.date"), min_value=date.today() + timedelta(days=1), key="slot_date")
    stime = c2.time_input(t("portal.time"), value=time(10, 0), step=timedelta(minutes=30), key="slot_time")
    c3.write("")
    if c3.button(t("portal.add_slot"), type="primary"):
        db.add_slot(conn, pro["id"], f"{sd:%Y-%m-%d} {stime:%H:%M}")
        st.rerun()

    slots = db.list_slots(conn, pro["id"], only_free=False, from_dt=datetime.now().strftime("%Y-%m-%d %H:%M"))
    for s in slots:
        a, b = st.columns([4, 1])
        a.write(f"{s['slot_start']}  —  {t('portal.booked') if s['is_booked'] else t('portal.free')}")
        if not s["is_booked"] and b.button(t("portal.remove"), key=f"rm_{s['id']}"):
            db.delete_slot(conn, s["id"])
            st.rerun()
