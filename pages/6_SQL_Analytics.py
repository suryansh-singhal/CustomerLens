"""Run the project's parameterised .sql files live against PostgreSQL."""
import streamlit as st

from src.database.connection import db_available, list_query_files, read_sql_file, run_sql_file
from src.visualization.ui import csv_button, load_or_stop, page_setup, sidebar_filters

page_setup("SQL Analytics", "🗄️")
fact, rfm, source = load_or_stop()
df, rfm_f, flt = sidebar_filters(fact, rfm, source)
st.title("🗄️ SQL Analytics")
st.caption("Each query lives in sql/*.sql and is executed with bound parameters (no string formatting). "
           "Date range and country filters apply; segment/category filters do not.")

if not db_available():
    st.info("PostgreSQL is not reachable, so live SQL is disabled. Start it with `docker compose up -d db` "
            "and run `python -m scripts.run_pipeline`.")
    st.stop()

files = {p.name: p for p in list_query_files()}
name = st.selectbox("Query", list(files), key="sql_query")
top_n = st.slider("top_n (used by top-N queries)", 5, 50, 10, key="sql_topn")
countries = flt.countries or sorted(fact["country"].unique())
params = {"start_date": flt.start.date().isoformat(), "end_date": flt.end.date().isoformat(),
          "countries": countries, "top_n": top_n}
st.code(read_sql_file(name), language="sql")
try:
    res = run_sql_file(name, params)
    st.dataframe(res, width="stretch", hide_index=True)
    csv_button(res, "Download result (CSV)", f"{name.replace('.sql', '')}.csv", "dl_sql")
except Exception as exc:  # noqa: BLE001
    st.error(f"Query failed: {exc}")
