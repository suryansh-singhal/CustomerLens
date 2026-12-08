"""Customer Segmentation: RFM segments (primary) and K-Means (secondary)."""
import streamlit as st

from src.analytics import clustering, rfm as rfm_mod
from src.visualization import charts
from src.visualization.ui import csv_button, empty_guard, load_or_stop, page_setup, sidebar_filters

page_setup("Customer Segmentation", "🧩")
fact, rfm, source = load_or_stop()
df, rfm_f, flt = sidebar_filters(fact, rfm, source)
st.title("🧩 Customer Segmentation")
empty_guard(df)

summary = rfm_mod.segment_summary(rfm_f)
# Revenue contribution within the filtered window (transactions), by segment
rev_window = df.groupby("segment", as_index=False)["revenue"].sum().rename(columns={"revenue": "window_revenue"})

c1, c2 = st.columns(2)
c1.plotly_chart(charts.segment_bar(summary, "customers", "Segment distribution (customers)"), width="stretch")
c2.plotly_chart(charts.segment_bar(rev_window.rename(columns={"window_revenue": "revenue"}), "revenue",
                                   "Revenue contribution by segment (selected period)"), width="stretch")
st.plotly_chart(charts.segment_share(summary), width="stretch")

c3, c4 = st.columns(2)
c3.plotly_chart(charts.rfm_score_distribution(rfm_f), width="stretch")
c4.plotly_chart(charts.rfm_heatmap(rfm_f), width="stretch")
st.plotly_chart(charts.rfm_histograms(rfm_f), width="stretch")

st.subheader("Segment table")
st.dataframe(summary, width="stretch", hide_index=True)
d1, d2 = st.columns(2)
with d1:
    csv_button(summary, "Download segment summary (CSV)", "segment_summary.csv", "dl_seg")
with d2:
    csv_button(rfm_f.drop(columns=["kmeans_cluster"]), "Download RFM scores (CSV)", "rfm_scores.csv", "dl_rfm")

with st.expander("How segments are defined (rules, first match wins)"):
    st.markdown("Scores use quintile cut-points (20/40/60/80th percentiles); customers with equal values share a score. "
                "Recency is reversed so 5 = most recent.")
    st.markdown(rfm_mod.SEGMENT_DOC)

st.divider()
st.subheader("Secondary method: K-Means clustering")
st.caption("Features: log1p(Recency, Frequency, Monetary) → standardised. Fitted on all customers; k chosen by best "
           "silhouette between 3 and 6.")


@st.cache_data(show_spinner="Fitting K-Means...")
def run_kmeans(rfm_all):
    out, profile, scores = clustering.fit_kmeans(rfm_all.drop(columns=["kmeans_cluster"]))
    ct, ari = clustering.compare_with_rfm(out)
    return out, profile, scores, ct, ari


km, profile, scores, ct, ari = run_kmeans(rfm)
k1, k2 = st.columns(2)
k1.plotly_chart(charts.silhouette_chart(scores), width="stretch")
k2.plotly_chart(charts.cluster_scatter(km), width="stretch")
st.write(f"**Chosen k = {profile.shape[0]}** · cluster 1 = highest-spending cluster")
st.dataframe(profile, width="stretch", hide_index=True)
st.plotly_chart(charts.crosstab_heatmap(ct), width="stretch")
st.markdown(
    f"**Comparison:** adjusted Rand index between RFM segments and clusters = **{ari:.2f}** "
    "(0 = unrelated, 1 = identical). Clusters separate broad value tiers (high-frequency/high-spend vs lapsed "
    "low-spend), while the 10 RFM segments additionally split customers by *recency* and are directly actionable. "
    "Use RFM for campaign targeting (readable rules, stable labels); use K-Means to sanity-check the rules or find "
    "structure the rules miss.")
