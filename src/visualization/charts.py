"""Plotly chart builders. Every function returns a ``plotly.graph_objects.Figure``."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.analytics.rfm import SEGMENT_ORDER

PRIMARY = "#2563EB"
ACCENT = "#F59E0B"
MUTED = "#94A3B8"
SEGMENT_COLORS = {
    "Champions": "#15803D", "Loyal Customers": "#22C55E", "Potential Loyalists": "#84CC16",
    "New Customers": "#06B6D4", "Promising Customers": "#3B82F6", "Customers Needing Attention": "#F59E0B",
    "At Risk": "#F97316", "Can't Lose Them": "#DC2626", "Hibernating": "#94A3B8", "Lost Customers": "#64748B",
}


def _style(fig: go.Figure, title: str, height: int = 380) -> go.Figure:
    fig.update_layout(title=dict(text=title, x=0, font=dict(size=16)), height=height, template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=10, r=40, t=75, b=10),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                      font=dict(family="Inter, Segoe UI, sans-serif", size=12))
    return fig


def revenue_trend(monthly: pd.DataFrame, currency: str = "$") -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=monthly["month"], y=monthly["revenue"], name="Revenue", marker_color=PRIMARY,
                hovertemplate=f"%{{x|%b %Y}}<br>Revenue: {currency}%{{y:,.0f}}<extra></extra>")
    fig.add_scatter(x=monthly["month"], y=monthly["orders"], name="Orders", mode="lines+markers",
                    line=dict(color=ACCENT, width=2), secondary_y=True)
    fig.update_yaxes(title_text=f"Revenue ({currency})", secondary_y=False)
    fig.update_yaxes(title_text="Orders", secondary_y=True, showgrid=False)
    return _style(fig, "Monthly revenue and orders")


def segment_bar(summary: pd.DataFrame, value: str = "customers", title: str = "Customers by segment") -> go.Figure:
    s = summary.set_index("segment").reindex([x for x in SEGMENT_ORDER if x in set(summary["segment"])]).reset_index()
    fig = px.bar(s, x=value, y="segment", orientation="h", color="segment", color_discrete_map=SEGMENT_COLORS,
                 text=value, category_orders={"segment": SEGMENT_ORDER})
    fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False)
    fig.update_layout(showlegend=False, yaxis=dict(autorange="reversed", title=""), xaxis_title=value.replace("_", " ").title())
    return _style(fig, title)


def segment_share(summary: pd.DataFrame) -> go.Figure:
    """Customers % vs revenue % per segment (shows how value concentrates)."""
    s = summary.set_index("segment").reindex([x for x in SEGMENT_ORDER if x in set(summary["segment"])]).reset_index()
    fig = go.Figure()
    fig.add_bar(x=s["segment"], y=s["pct_customers"], name="% of customers", marker_color=MUTED)
    fig.add_bar(x=s["segment"], y=s["pct_revenue"], name="% of revenue", marker_color=PRIMARY)
    fig.update_layout(barmode="group", yaxis_title="%", xaxis_tickangle=-30)
    return _style(fig, "Customer share vs revenue share by segment", 420)


def rfm_histograms(rfm: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Recency (days)", "Frequency (orders)", "Monetary (spend)"))
    for i, (col, color) in enumerate([("recency_days", PRIMARY), ("frequency", ACCENT), ("monetary", "#10B981")], start=1):
        fig.add_histogram(x=rfm[col], marker_color=color, nbinsx=30, showlegend=False, row=1, col=i)
    return _style(fig, "Distribution of raw RFM values", 330)


def rfm_score_distribution(rfm: pd.DataFrame) -> go.Figure:
    rows = []
    for col, name in [("r_score", "Recency"), ("f_score", "Frequency"), ("m_score", "Monetary")]:
        vc = rfm[col].value_counts().reindex(range(1, 6), fill_value=0)
        rows += [{"score": int(k), "customers": int(v), "metric": name} for k, v in vc.items()]
    fig = px.bar(pd.DataFrame(rows), x="score", y="customers", color="metric", barmode="group",
                 color_discrete_sequence=[PRIMARY, ACCENT, "#10B981"])
    return _style(fig, "RFM score distribution (5 = best)")


def rfm_heatmap(rfm: pd.DataFrame) -> go.Figure:
    piv = rfm.pivot_table(index="r_score", columns="f_score", values="customer_id", aggfunc="count").reindex(
        index=range(5, 0, -1), columns=range(1, 6))
    fig = px.imshow(piv, text_auto=True, color_continuous_scale="Blues", aspect="auto",
                    labels=dict(x="Frequency score", y="Recency score", color="Customers"))
    return _style(fig, "Customers by Recency x Frequency score")


def bar_h(df: pd.DataFrame, x: str, y: str, title: str, color: str = PRIMARY, height: int = 400) -> go.Figure:
    d = df.sort_values(x)
    fig = px.bar(d, x=x, y=y, orientation="h", text=x)
    fig.update_traces(marker_color=color, texttemplate="%{text:,.0f}", textposition="outside")
    fig.update_layout(yaxis_title="", xaxis_title=x.replace("_", " ").title())
    return _style(fig, title, height)


def country_chart(df: pd.DataFrame) -> go.Figure:
    return bar_h(df.head(15), "revenue", "country", "Revenue by country", PRIMARY, 420)


def seasonality_month(by_month: pd.DataFrame) -> go.Figure:
    fig = px.bar(by_month, x="month_name", y="avg_monthly_revenue")
    fig.update_traces(marker_color=PRIMARY)
    fig.update_layout(xaxis_title="", yaxis_title="Average revenue per month")
    return _style(fig, "Seasonality: average revenue by calendar month", 340)


def seasonality_weekday(wd: pd.DataFrame) -> go.Figure:
    fig = px.bar(wd, x="weekday", y="revenue")
    fig.update_traces(marker_color=ACCENT)
    fig.update_layout(xaxis_title="", yaxis_title="Revenue")
    return _style(fig, "Revenue by day of week", 340)


def category_trend(df: pd.DataFrame) -> go.Figure:
    d = df.assign(month=df["order_date"].dt.to_period("M").dt.to_timestamp()).groupby(["month", "category"], as_index=False)["revenue"].sum()
    fig = px.area(d, x="month", y="revenue", color="category", color_discrete_sequence=px.colors.qualitative.Safe)
    return _style(fig, "Monthly revenue by product category", 400)


def orders_distribution(dist: pd.DataFrame) -> go.Figure:
    fig = px.bar(dist, x="orders_per_customer", y="customers", text="customers")
    fig.update_traces(marker_color=PRIMARY, textposition="outside")
    fig.update_layout(xaxis_title="Orders per customer", yaxis_title="Customers")
    return _style(fig, "How many orders do customers place?", 340)


def aov_histogram(orders: pd.DataFrame) -> go.Figure:
    fig = px.histogram(orders, x="order_value", nbins=40)
    fig.update_traces(marker_color="#10B981")
    fig.update_layout(xaxis_title="Order value", yaxis_title="Orders")
    return _style(fig, "Order value distribution", 340)


def cohort_heatmap(matrix: pd.DataFrame) -> go.Figure:
    fig = px.imshow(matrix, text_auto=".0f", aspect="auto", color_continuous_scale="Blues",
                    labels=dict(x="Months since first order", y="Acquisition cohort", color="Retention %"))
    fig.update_xaxes(side="top")
    return _style(fig, "Monthly retention matrix (% of cohort active)", max(420, 22 * len(matrix) + 120))


def retention_curve(curve: pd.DataFrame) -> go.Figure:
    fig = px.line(curve, x="months_since", y="retention_pct", markers=True)
    fig.update_traces(line_color=PRIMARY)
    fig.update_layout(xaxis_title="Months since first order", yaxis_title="Customers still active (%)")
    return _style(fig, "Average retention curve (customer-weighted)", 340)


def silhouette_chart(scores: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_scatter(x=scores["k"], y=scores["inertia"], name="Inertia (elbow)", mode="lines+markers", line=dict(color=PRIMARY))
    fig.add_scatter(x=scores["k"], y=scores["silhouette"], name="Silhouette", mode="lines+markers",
                    line=dict(color=ACCENT), secondary_y=True)
    fig.update_xaxes(title_text="k (clusters)", dtick=1)
    fig.update_yaxes(title_text="Inertia", secondary_y=False)
    fig.update_yaxes(title_text="Silhouette", secondary_y=True, showgrid=False)
    return _style(fig, "Choosing k: elbow and silhouette")


def cluster_scatter(rfm: pd.DataFrame) -> go.Figure:
    d = rfm.assign(cluster=rfm["kmeans_cluster"].astype(str),
                   spend_size=np.log10(rfm["monetary"].clip(lower=1)) + 1)
    fig = px.scatter(d, x="recency_days", y="frequency", color="cluster", size="spend_size", size_max=14, opacity=0.85,
                     hover_data=["customer_id", "segment", "monetary"], log_y=True,
                     category_orders={"cluster": sorted(d["cluster"].unique())},
                     color_discrete_sequence=["#38BDF8", "#F59E0B", "#F472B6", "#A3E635", "#A78BFA", "#FB7185"])
    fig.update_yaxes(tickvals=[1, 2, 3, 5, 10, 20, 30], ticktext=["1", "2", "3", "5", "10", "20", "30"])
    fig.update_layout(xaxis_title="Recency (days)", yaxis_title="Frequency (log scale)")
    return _style(fig, "K-Means clusters (bubble size = log of spend)", 420)


def crosstab_heatmap(ct: pd.DataFrame) -> go.Figure:
    ct = ct.reindex([s for s in SEGMENT_ORDER if s in ct.index])
    fig = px.imshow(ct, text_auto=True, aspect="auto", color_continuous_scale="Purples",
                    labels=dict(x="K-Means cluster", y="RFM segment", color="Customers"))
    return _style(fig, "RFM segments vs K-Means clusters", 400)
