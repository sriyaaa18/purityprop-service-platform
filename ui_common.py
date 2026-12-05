"""
Shared UI: database connection, sidebar, styling and reusable cards.

app.py calls setup_sidebar() and inject_css() once per run, so every page gets them.
"""

from html import escape

import streamlit as st

from core import db
from texts import cat, status, t

STATUS_COLOURS = {"Requested": "orange", "Confirmed": "green", "Rescheduled": "blue", "Cancelled": "gray"}


# ------------------------------------------------------------------ database
@st.cache_resource
def get_conn():
    """One shared DB connection. Builds the database from the CSVs on first run."""
    conn = db.get_conn()
    db.init_db(conn)
    if conn.execute("SELECT COUNT(*) AS n FROM professionals").fetchone()["n"] == 0:
        from scripts.seed import ROOT, load_csv, open_sample_slots
        load_csv(conn, ROOT / "data" / "real_professionals.csv")
        load_csv(conn, ROOT / "data" / "demo_professionals.csv")
        open_sample_slots(conn)
    return conn


# ------------------------------------------------------------------ sidebar
def setup_sidebar():
    """App name and tagline under the page menu (shown on every page)."""
    with st.sidebar:
        st.markdown(
            f"<div class='pp-brand'><div class='pp-brand-name'>{escape(t('app.name'))}</div>"
            f"<small>{escape(t('app.tagline'))}</small></div>",
            unsafe_allow_html=True,
        )
        st.caption(t("side.prototype"))


CSS = """
<style>
/* Serif headings like PurityProp; body text uses Streamlit's serif theme font (config.toml). */
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700&display=swap');
h1, h2, h3, h4, .pp-hero h1, .pp-brand-name {
    font-family: 'Playfair Display', serif !important;
    letter-spacing: .01em;
}
h1 { font-weight: 600; }
.block-container { padding-top: 2rem; max-width: 1200px; }

/* bordered containers = quiet cards */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px !important;
    border-color: rgba(128,120,105,.25) !important;
}

/* sidebar brand */
.pp-brand { margin: .2rem 0 1rem; line-height: 1.3; }
.pp-brand-name { font-size: 1.25rem; font-weight: 600; }
.pp-brand small { opacity: .7; }

/* hero: calm panel, centred, no gradient */
.pp-hero {
    text-align: center; padding: 2.6rem 2rem 2.2rem; margin-bottom: 1.4rem;
    border: 1px solid rgba(128,120,105,.22); border-radius: 18px;
    background: rgba(128,120,105,.06);
}
.pp-hero h1 { font-size: 2.2rem; margin: 0 0 .7rem; line-height: 1.25; }
.pp-hero p { font-size: 1.05rem; opacity: .8; max-width: 760px; margin: 0 auto; }

/* chips for services */
.pp-chips { display:flex; flex-wrap:wrap; gap:.35rem; margin:.35rem 0 .6rem; }
.pp-chip {
    background: rgba(59,91,165,.08); border: 1px solid rgba(59,91,165,.25);
    border-radius: 999px; padding: .15rem .7rem; font-size: .82rem;
}
.pp-meta { font-size: .8rem; opacity: .65; margin-top: .3rem; }
.pp-cat { font-size: .75rem; letter-spacing: .08em; text-transform: uppercase; opacity: .6; margin-bottom: .15rem; }

/* numbered steps on home */
.pp-step { display:flex; gap:.7rem; align-items:flex-start; }
.pp-step-num {
    flex: 0 0 auto; width: 1.9rem; height: 1.9rem; border-radius: 50%;
    border: 1px solid rgba(59,91,165,.5); color: inherit;
    display:flex; align-items:center; justify-content:center; font-weight:600;
}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ small pieces
def record_badge(pro) -> str:
    if pro["record_type"] == "DEMO":
        return f":orange-badge[{t('badge.demo')}]"
    return f":green-badge[{t('badge.real')}]"


def status_badge(name: str) -> str:
    return f":{STATUS_COLOURS.get(name, 'gray')}-badge[{status(name)}]"


def chips(items) -> str:
    return "<div class='pp-chips'>" + "".join(f"<span class='pp-chip'>{escape(i)}</span>" for i in items) + "</div>"


def show_card(pro, max_services=3):
    """Short summary card for search results: who they are, where, and a few services.

    The full details (contact, source, date checked) are on the profile page.
    """
    st.markdown(f"<div class='pp-cat'>{escape(cat(pro['category']))}</div>", unsafe_allow_html=True)
    st.markdown(f"#### {pro['name']}  {record_badge(pro)}")
    st.markdown(f"**{t('profile.areas')}:** {pro['areas_served']}")
    services = db.split_list(pro["services_offered"])
    shown = services[:max_services]
    if len(services) > max_services:
        shown.append(t("profile.more_services", n=len(services) - max_services))
    st.markdown(chips(shown), unsafe_allow_html=True)


def show_profile(pro):
    """Full profile: name, services, areas, public contact/website, source and date checked.

    Business data is HTML-escaped before being placed in custom HTML.
    """
    st.markdown(f"<div class='pp-cat'>{escape(cat(pro['category']))}</div>", unsafe_allow_html=True)
    st.markdown(f"## {pro['name']}  {record_badge(pro)}")

    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown(f"**{t('profile.services')}**")
        st.markdown(chips(db.split_list(pro["services_offered"])), unsafe_allow_html=True)
        st.markdown(f"**{t('profile.areas')}:** {pro['areas_served']}")

    with right, st.container(border=True):
        # Public contact: only what the business published (or agreed to share)
        st.markdown(f"**{t('profile.contact')}**")
        rows = [
            (t("profile.phone"), pro["phone"]),
            (t("profile.email"), pro["email"]),
            (t("profile.website"), f"[{pro['website']}]({pro['website']})" if pro["website"] else None),
            (t("profile.address"), pro["address"]),
        ]
        shown = [f"{label}: {value}" for label, value in rows if value]
        st.markdown("  \n".join(shown) if shown else f"_{t('profile.not_listed')}_")

    # Where the information came from, and when it was last checked
    with st.container(border=True):
        st.markdown(f"**{t('profile.source_title')}**")
        source = pro["source"] or t("common.none")
        if source.startswith("http"):
            source = f"[{source}]({source})"
        st.markdown(
            f"{t('profile.source')}: {source}  \n"
            f"{t('profile.checked')}: {pro['date_checked'] or t('common.none')}  \n"
            f"{t('manage.check_status')}: {pro['check_status']}"
        )
        st.caption(t("profile.disclaimer"))


def show_status_for_user(name: str):
    msg = t(f"status_msg.{name}")
    {"Confirmed": st.success, "Cancelled": st.error, "Rescheduled": st.info}.get(name, st.warning)(msg)


def go_profile(pro_id: int):
    """Open one professional's profile page (the id is also put in the URL)."""
    st.session_state["profile_id"] = pro_id
    st.switch_page("pages/profile.py", query_params={"id": pro_id})


def go_request(pro_id: int):
    st.session_state["selected_pro_id"] = pro_id
    st.switch_page("pages/request.py")
