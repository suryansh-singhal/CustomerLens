"""Business recommendations generated from the computed results."""
import pandas as pd
import streamlit as st

from src.analytics import recommendations
from src.config import get_settings
from src.visualization.ui import csv_button, empty_guard, load_or_stop, page_setup, sidebar_filters

page_setup("Recommendations", "💡")
fact, rfm, source = load_or_stop()
df, rfm_f, flt = sidebar_filters(fact, rfm, source)
st.title("💡 Business Recommendations")
st.caption("Generated from the currently filtered data. Every number below is computed, not hard-coded.")
empty_guard(df)

recs = recommendations.generate(df, rfm_f, get_settings().currency)
if not recs:
    st.info("Not enough data to generate recommendations.")
    st.stop()

icons = {"High": "🔴", "Medium": "🟠", "Low": "🟢"}
for r in recs:
    with st.container(border=True):
        st.markdown(f"{icons[r.priority]} **{r.area}** · priority: {r.priority}")
        st.markdown(f"**Insight:** {r.insight}")
        st.markdown(f"**Action:** {r.action}")
csv_button(pd.DataFrame([r.__dict__ for r in recs]), "Download recommendations (CSV)", "recommendations.csv", "dl_recs")
