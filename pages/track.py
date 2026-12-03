import streamlit as st

from core.booking import BookingError, change_status, get_request_by_ref, history
from texts import status, t
from ui_common import get_conn, show_status_for_user, status_badge

conn = get_conn()
st.title(t("track.title"))

with st.form("lookup_form"):
    c1, c2 = st.columns(2)
    ref = c1.text_input(t("track.ref"), placeholder="PP-XXXXXX")
    contact = c2.text_input(t("track.contact"))
    if st.form_submit_button(t("track.find"), type="primary"):
        st.session_state["lookup"] = (ref, contact)

if "lookup" not in st.session_state:
    st.stop()

req = get_request_by_ref(conn, *st.session_state["lookup"])
if req is None:
    st.error(t("track.not_found"))
    st.stop()

with st.container(border=True):
    st.markdown(f"### {req['ref_code']}  {status_badge(req['status'])}")
    show_status_for_user(req["status"])

    dash = t("common.none")
    c1, c2 = st.columns(2)
    c1.markdown(
        f"**{t('track.professional')}:** {req['professional_name']}  \n"
        f"**{t('track.service')}:** {req['service_needed']}  \n"
        f"**{t('common.area')}:** {req['area']}  \n"
        f"**{t('track.asked')}:** {req['preferred_datetime']}"
    )
    c2.markdown(
        f"**{t('track.appointment')}:** {req['appointment_datetime'] or '— ' + t('track.not_confirmed') + ' —'}  \n"
        f"**{t('track.message')}:** {req['professional_note'] or dash}  \n"
        f"**{t('track.your_notes')}:** {req['notes'] or dash}"
    )

    # User actions: accept a proposed new time, or cancel
    if req["status"] == "Rescheduled":
        st.info(t("track.new_time", time=req["appointment_datetime"]))
        if st.button(t("track.accept"), type="primary"):
            try:
                change_status(conn, req["id"], "Confirmed", by="user", note="User accepted the new time")
                st.rerun()
            except BookingError as e:
                st.error(str(e))
    if req["status"] != "Cancelled":
        if st.button(t("track.cancel")):
            change_status(conn, req["id"], "Cancelled", by="user", note="Cancelled by user")
            st.rerun()

st.markdown(f"#### {t('track.timeline')}")
for h in history(conn, req["id"]):
    st.markdown(
        f"- `{h['changed_at']}` — **{status(h['new_status'])}** {t('track.by', who=t('who.' + h['changed_by']))}"
        + (f" — _{h['note']}_" if h["note"] else "")
    )
