import streamlit as st

from core import db
from texts import cat, t
from ui_common import get_conn, go_request, show_profile

conn = get_conn()
st.title(t("find.title"))

has_real = conn.execute("SELECT COUNT(*) AS n FROM professionals WHERE record_type='REAL'").fetchone()["n"] > 0

f1, f2, f3, f4 = st.columns([2, 2, 2, 1.3])
category = f1.selectbox(
    t("common.category"), ["All"] + db.CATEGORIES, key="find_category",
    format_func=lambda c: t("common.all") if c == "All" else cat(c),
)
area = f2.selectbox(t("common.area"), ["All"] + db.all_areas(conn),
                    format_func=lambda a: t("common.all") if a == "All" else a)
keyword = f3.text_input(t("find.keyword"), placeholder=t("find.keyword_ph"))
# Real records are the main directory; demo profiles are hidden unless asked for
include_demo = f4.toggle(t("find.show_demo"), value=not has_real)

results = db.list_professionals(conn, category=category, area=area, keyword=keyword, include_demo=include_demo)
st.markdown(t("find.count", n=len(results)))

# Log the search for Market Gaps analytics – only when the filters actually change,
# because Streamlit reruns this script on every click.
search_key = (category, area, keyword.strip().lower())
if search_key != st.session_state.get("last_logged_search") and (category != "All" or area != "All" or keyword):
    db.log_search(conn, "directory", category, area, keyword, len(results))
    st.session_state["last_logged_search"] = search_key

if not results:
    st.info(t("find.none"))

# Two cards per row
cols = st.columns(2)
for i, pro in enumerate(results):
    with cols[i % 2].container(border=True):
        show_profile(pro)
        if st.button(t("common.request_btn"), key=f"req_{pro['id']}", type="primary"):
            go_request(pro["id"])
