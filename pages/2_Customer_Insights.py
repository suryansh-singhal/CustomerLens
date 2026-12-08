"""Customer Insights: top, high-value and at-risk customers, purchase behaviour."""
import streamlit as st

from src.analytics import metrics
from src.visualization import charts
from src.visualization.ui import csv_button, empty_guard, load_or_stop, money, page_setup, sidebar_filters

page_setup("Customer Insights", "👥")
fact, rfm, source = load_or_stop()
df, rfm_f, flt = sidebar_filters(fact, rfm, source)
st.title("👥 Customer Insights")
empty_guard(df)

tab1, tab2, tab3, tab4 = st.tabs(["Top customers", "High-value customers", "At-risk customers", "Purchase behaviour"])

with tab1:
    n = st.slider("How many customers", 5, 50, 10, key="top_n_cust")
    top = metrics.top_customers(df, n)
    st.dataframe(top, width="stretch", hide_index=True)
    csv_button(top, "Download top customers (CSV)", "top_customers.csv", "dl_top")

with tab2:
    cutoff = rfm_f["monetary"].quantile(0.90)
    hv = rfm_f[(rfm_f["monetary"] >= cutoff)].sort_values("monetary", ascending=False)
    st.write(f"Top 10% by lifetime spend (≥ {money(cutoff)}): **{len(hv):,} customers** generate "
             f"**{hv['monetary'].sum() / rfm_f['monetary'].sum() * 100:.1f}%** of spend.")
    st.dataframe(hv[["customer_id", "segment", "rfm_score", "recency_days", "frequency", "monetary"]],
                 width="stretch", hide_index=True)
    csv_button(hv, "Download high-value customers (CSV)", "high_value_customers.csv", "dl_hv")

with tab3:
    risk = rfm_f[rfm_f["segment"].isin(["At Risk", "Can't Lose Them"])].sort_values("monetary", ascending=False)
    st.write(f"**{len(risk):,} customers** are At Risk / Can't Lose Them, representing {money(risk['monetary'].sum())} "
             "of historical spend. Prioritise by value:")
    st.dataframe(risk[["customer_id", "segment", "rfm_score", "recency_days", "frequency", "monetary"]],
                 width="stretch", hide_index=True)
    csv_button(risk, "Download at-risk customers (CSV)", "at_risk_customers.csv", "dl_risk")

with tab4:
    dist, gap = metrics.purchase_frequency(df)
    orders = metrics.order_table(df)
    c1, c2 = st.columns(2)
    c1.plotly_chart(charts.orders_distribution(dist), width="stretch")
    c2.plotly_chart(charts.aov_histogram(orders), width="stretch")
    k = metrics.kpis(df)
    m = st.columns(3)
    m[0].metric("Avg days between orders", f"{gap:.0f}" if gap == gap else "n/a")
    m[1].metric("Orders per customer", f"{k['orders_per_customer']:.2f}")
    m[2].metric("Repeat customer rate", f"{k['repeat_rate']:.1f}%")
