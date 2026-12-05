"""One professional's full profile.

Opened from the "View profile" button on Find professionals or Smart match.
The professional's id comes from the URL (?id=3), so a profile link can be shared or refreshed.
"""

from datetime import datetime

import streamlit as st

from core import db
from texts import t
from ui_common import get_conn, go_request, show_profile

conn = get_conn()

# Which professional? From the URL first, then from the last button clicked.
pro_id = st.query_params.get("id") or st.session_state.get("profile_id")
pro = db.get_professional(conn, int(pro_id)) if str(pro_id or "").isdigit() else None

if st.button(t("profile.back")):
    st.switch_page("pages/find.py")

if pro is None:
    st.info(t("profile.missing"))
    st.stop()

show_profile(pro)

# Next open slots, so the user knows what to expect before requesting
st.markdown(f"#### {t('profile.next_slots')}")
slots = db.list_slots(conn, pro["id"], only_free=True, from_dt=datetime.now().strftime("%Y-%m-%d %H:%M"))[:5]
if slots:
    st.markdown("  \n".join(
        datetime.strptime(s["slot_start"], "%Y-%m-%d %H:%M").strftime("%a %d %b %Y, %I:%M %p") for s in slots
    ))
else:
    st.caption(t("profile.no_slots"))

if st.button(t("common.request_btn"), type="primary"):
    go_request(pro["id"])
