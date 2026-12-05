"""
PurityProp Services – entry point.

Run:  streamlit run app.py

This file is the ROUTER: it sets up the page, the sidebar and the styling, then decides
which page in pages/ to show.
"""

import streamlit as st

from texts import t
from ui_common import inject_css, setup_sidebar

st.set_page_config(page_title="PurityProp Services", layout="wide")

setup_sidebar()
inject_css()

pages = {
    t("nav.customers"): [
        st.Page("pages/home.py", title=t("nav.home"), default=True),
        st.Page("pages/find.py", title=t("nav.find")),
        st.Page("pages/match.py", title=t("nav.match")),
        st.Page("pages/request.py", title=t("nav.request")),
        st.Page("pages/track.py", title=t("nav.track")),
        # Opened from "View profile" buttons, so it is not listed in the menu
        st.Page("pages/profile.py", title=t("nav.profile"), visibility="hidden"),
    ],
    t("nav.professionals"): [
        st.Page("pages/portal.py", title=t("nav.portal")),
        st.Page("pages/manage.py", title=t("nav.manage")),
    ],
    t("nav.business"): [
        st.Page("pages/insights.py", title=t("nav.insights")),
        st.Page("pages/market_gaps.py", title=t("nav.gaps")),
    ],
}

st.navigation(pages).run()
