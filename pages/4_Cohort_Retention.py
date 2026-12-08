"""Cohort & Retention Analysis."""
import streamlit as st

from src.analytics import cohort, metrics
from src.visualization import charts
from src.visualization.ui import csv_button, empty_guard, load_or_stop, page_setup, sidebar_filters

page_setup("Cohort & Retention", "🔁")
fact, rfm, source = load_or_stop()
df, rfm_f, flt = sidebar_filters(fact, rfm, source)
st.title("🔁 Cohort & Retention")
st.caption("Cohort = month of a customer's first order (taken from the full history, so date filters don't relabel cohorts).")
empty_guard(df)

long = cohort.cohort_counts(df, history=fact)
matrix = cohort.retention_matrix(long)
curve = cohort.average_retention_curve(long)

if matrix.empty:
    st.warning("Not enough data for a retention matrix.")
    st.stop()

st.plotly_chart(charts.cohort_heatmap(matrix), width="stretch")
c1, c2 = st.columns(2)
c1.plotly_chart(charts.retention_curve(curve), width="stretch")
dist, gap = metrics.purchase_frequency(df)
c2.plotly_chart(charts.orders_distribution(dist), width="stretch")

k = metrics.kpis(df)
m = st.columns(3)
m[0].metric("Repeat customer rate", f"{k['repeat_rate']:.1f}%")
m[1].metric("Avg days between orders", f"{gap:.0f}" if gap == gap else "n/a")
sizes = long[long["months_since"] == 0].set_index("cohort_month")["cohort_size"]
m[2].metric("Avg cohort size", f"{sizes.mean():.0f}")

st.subheader("Acquisition cohorts")
st.dataframe(sizes.rename("new customers").reset_index().assign(
    cohort_month=lambda d: d["cohort_month"].dt.strftime("%Y-%m")), width="stretch", hide_index=True)
csv_button(matrix.reset_index().rename(columns={"cohort_month": "cohort"}), "Download retention matrix (CSV)",
           "retention_matrix.csv", "dl_ret")
