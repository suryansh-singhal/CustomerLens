"""CustomerLens - Executive Overview (Streamlit entry point). Run: streamlit run app.py"""
import streamlit as st

from src.analytics import metrics
from src.config import get_settings
from src.data.access import load_quality_report
from src.visualization import charts
from src.visualization.ui import csv_button, empty_guard, load_or_stop, money, page_setup, sidebar_filters

page_setup("Executive Overview", "🔎")
fact, rfm, source = load_or_stop()
df, rfm_f, flt = sidebar_filters(fact, rfm, source)

st.title("🔎 CustomerLens")
st.caption("Customer Segmentation & RFM Analysis · Executive Overview · all data is synthetic (seed-fixed generator)")
empty_guard(df)

k = metrics.kpis(df)
c = st.columns(5)
c[0].metric("Revenue", money(k["revenue"]))
c[1].metric("Orders", f"{k['orders']:,}")
c[2].metric("Customers", f"{k['customers']:,}")
c[3].metric("Avg order value", f"{get_settings().currency}{k['aov']:,.2f}")
c[4].metric("Repeat rate", f"{k['repeat_rate']:.1f}%")

monthly = metrics.monthly_revenue(df)
st.plotly_chart(charts.revenue_trend(monthly), width="stretch")

left, right = st.columns(2)
with left:
    st.metric("Orders per customer", f"{k['orders_per_customer']:.2f}")
with right:
    st.metric("Revenue per customer", money(k["revenue_per_customer"]))

with st.expander("Monthly table"):
    st.dataframe(monthly.assign(month=monthly["month"].dt.strftime("%Y-%m")), width="stretch", hide_index=True)
    csv_button(monthly, "Download monthly revenue (CSV)", "monthly_revenue.csv", "dl_monthly")

with st.expander("Data quality: before vs after cleaning"):
    rep = load_quality_report()
    if rep is None:
        st.info("Run `python -m scripts.run_pipeline` to generate the data-quality report.")
    else:
        import pandas as pd

        b, a = rep["before"], rep["after"]
        rows = ["rows", "unique_orders", "unique_customers", "duplicate_rows", "cancelled_rows",
                "invalid_quantity_rows", "invalid_price_rows"]
        st.dataframe(pd.DataFrame({"metric": rows, "before": [b[r] for r in rows], "after": [a[r] for r in rows]}),
                     width="stretch", hide_index=True)
        st.write("**Rows removed per step**")
        st.dataframe(pd.DataFrame(rep["steps"]), width="stretch", hide_index=True)
        st.write("**Missing values before:**", b["missing_values"])
        st.write("**Cleaning decisions**")
        st.markdown("\n".join(f"- {d}" for d in rep["decisions"]))
