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


def show_profile(pro, show_contact=True):
    """Profile card used in the directory and matching pages.

    Business data is HTML-escaped before being placed in custom HTML.
    """
    st.markdown(f"<div class='pp-cat'>{escape(cat(pro['category']))}</div>", unsafe_allow_html=True)
    st.markdown(f"#### {pro['name']}  {record_badge(pro)}")
    st.markdown(f"**{t('profile.areas')}:** {pro['areas_served']}")
    st.markdown(chips(db.split_list(pro["services_offered"])), unsafe_allow_html=True)
    if show_contact:
        parts = []
        if pro["phone"]:
            parts.append(pro["phone"])
        if pro["email"]:
            parts.append(pro["email"])
        if pro["website"]:
            parts.append(f"[{pro['website']}]({pro['website']})")
        if pro["address"]:
            parts.append(pro["address"])
        st.markdown(f"**{t('profile.contact')}:** " + ("  \n".join(parts) if parts else f"_{t('profile.not_listed')}_"))
    source = pro["source"] or t("common.none")
    if source.startswith("http"):
        source = f"<a href='{escape(source)}' target='_blank'>{escape(source[:60])}{'…' if len(source) > 60 else ''}</a>"
    else:
        source = escape(source)
    st.markdown(
        f"<div class='pp-meta'>{t('profile.source')}: {source} · {t('profile.checked')}: "
        f"{escape(pro['date_checked'] or t('common.none'))}<br>{escape(t('profile.disclaimer'))}</div>",
        unsafe_allow_html=True,
    )


def show_status_for_user(name: str):
    msg = t(f"status_msg.{name}")
    {"Confirmed": st.success, "Cancelled": st.error, "Rescheduled": st.info}.get(name, st.warning)(msg)


def go_request(pro_id: int):
    st.session_state["selected_pro_id"] = pro_id
    st.switch_page("pages/request.py")
