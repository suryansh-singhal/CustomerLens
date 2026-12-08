"""Product & Sales Analytics."""
import streamlit as st

from src.analytics import metrics
from src.visualization import charts
from src.visualization.ui import csv_button, empty_guard, load_or_stop, page_setup, sidebar_filters

page_setup("Product & Sales", "🛒")
fact, rfm, source = load_or_stop()
df, rfm_f, flt = sidebar_filters(fact, rfm, source)
st.title("🛒 Product & Sales Analytics")
empty_guard(df)

n = st.slider("Top N products", 5, 30, 10, key="top_n_prod")
tp = metrics.top_products(df, n)
c1, c2 = st.columns(2)
tp_chart = tp.assign(label=tp["description"].str.title())
c1.plotly_chart(charts.bar_h(tp_chart, "revenue", "label", f"Top {n} products by revenue", height=450), width="stretch")
c2.plotly_chart(charts.bar_h(metrics.category_revenue(df), "revenue", "category", "Revenue by category", "#10B981", 450),
                width="stretch")

ctry = metrics.revenue_by_country(df)
c3, c4 = st.columns([3, 2])
c3.plotly_chart(charts.country_chart(ctry), width="stretch")
c4.dataframe(ctry, width="stretch", hide_index=True, height=420)

by_month, weekday = metrics.seasonality(df)
c5, c6 = st.columns(2)
c5.plotly_chart(charts.seasonality_month(by_month), width="stretch")
c6.plotly_chart(charts.seasonality_weekday(weekday), width="stretch")
st.plotly_chart(charts.category_trend(df), width="stretch")

st.subheader("Downloads")
d1, d2, d3 = st.columns(3)
with d1:
    csv_button(tp, "Top products (CSV)", "top_products.csv", "dl_tp")
with d2:
    csv_button(ctry, "Revenue by country (CSV)", "revenue_by_country.csv", "dl_ctry")
with d3:
    csv_button(df, "Filtered transactions (CSV)", "filtered_transactions.csv", "dl_tx")
