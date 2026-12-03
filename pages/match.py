import streamlit as st

from core import db
from core.matching import WEIGHTS, rank_professionals
from texts import cat, t
from ui_common import get_conn, go_request, show_profile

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
    elif r["service_fit"]:
        out.append(t("match.similarity", pct=f"{r['service_fit']:.0%}"))
    out.append(t("match.demo") if pro["record_type"] == "DEMO" else t("match.checked", date=pro["date_checked"]))
    return out


results = st.session_state.get("match_results")
if results is not None:
    if not results:
        st.info(t("match.none"))
    for rank, r in enumerate(results, 1):
        with st.container(border=True):
            left, right = st.columns([3, 1.2])
            with left:
                show_profile(r["professional"], show_contact=False)
            with right:
                st.metric(f"#{rank} · {t('match.score')}", f"{r['score']:.0f}/100")
                st.progress(min(r["score"] / 100, 1.0))
                for line in reasons(r, st.session_state.get("match_area", area)):
                    st.markdown(f"- {line}")
                with st.popover(t("match.how")):
                    st.write(
                        f"{t('match.f_area')} {r['area_fit']:.0%} × {WEIGHTS['area']:.0%}  \n"
                        f"{t('match.f_service')} {r['service_fit']:.0%} × {WEIGHTS['service']:.0%}  \n"
                        f"{t('match.f_fresh')} {r['freshness']:.0%} × {WEIGHTS['freshness']:.0%}"
                    )
                if st.button(t("common.request_btn"), key=f"m_{r['professional']['id']}", type="primary"):
                    go_request(r["professional"]["id"])
