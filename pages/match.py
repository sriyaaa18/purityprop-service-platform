import streamlit as st

from core import db
from core.matching import rank_professionals
from texts import cat, t
from ui_common import get_conn, go_profile, go_request, show_card

conn = get_conn()
st.title(t("match.title"))
st.caption(t("match.caption"))

c1, c2 = st.columns(2)
category = c1.selectbox(t("common.category"), db.CATEGORIES, format_func=cat)
area = c2.selectbox(t("match.your_area"), db.all_areas(conn))
need = st.text_area(t("match.need"), placeholder=t("match.need_ph"))

if st.button(t("match.button"), type="primary"):
    ranked = rank_professionals(db.list_professionals(conn), category, area, need)
    st.session_state["match_results"] = ranked
    st.session_state["match_area"] = area
    # Log for Market Gaps: how many professionals actually serve this area, and the best score
    db.log_search(conn, "smart_match", category, area, need,
                  results_count=sum(r["area_fit"] for r in ranked),
                  top_score=ranked[0]["score"] if ranked else None)


def reasons(r, area):
    """Explain the score in words, from the raw facts matching.py returns."""
    pro = r["professional"]
    out = [t("match.serves", area=area) if r["area_fit"] else t("match.not_serves", area=area)]
    if r["matched_terms"]:
        out.append(t("match.matches", terms=", ".join(r["matched_terms"])))
    out.append(t("match.demo") if pro["record_type"] == "DEMO" else t("match.checked", date=pro["date_checked"]))
    return out


results = st.session_state.get("match_results")
if results is not None:
    if not results:
        st.info(t("match.none"))
    else:
        st.markdown(t("match.found", n=len(results)))
    for rank, r in enumerate(results, 1):
        pro = r["professional"]
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                if rank == 1 and r["area_fit"]:
                    st.markdown(f":blue-badge[{t('match.best')}]")
                show_card(pro)
                for line in reasons(r, st.session_state.get("match_area", area)):
                    st.markdown(f"- {line}")
            with right:
                if st.button(t("common.view_profile"), key=f"mv_{pro['id']}", width="stretch"):
                    go_profile(pro["id"])
                if st.button(t("common.request_btn"), key=f"m_{pro['id']}", type="primary", width="stretch"):
                    go_request(pro["id"])
