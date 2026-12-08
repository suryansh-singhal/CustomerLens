"""Generate business recommendations from computed results (nothing is hard-coded).

Every recommendation cites numbers computed from the data passed in. Which
recommendations appear - and their priority - depends on those numbers.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.analytics import cohort, metrics, rfm as rfm_mod


@dataclass
class Recommendation:
    area: str
    priority: str  # High / Medium / Low
    insight: str
    action: str


def _money(x: float, cur: str) -> str:
    return f"{cur}{x:,.0f}"


def generate(df: pd.DataFrame, rfm: pd.DataFrame, currency: str = "$") -> list[Recommendation]:
    """Build recommendations from transactions ``df`` and customer ``rfm`` table."""
    recs: list[Recommendation] = []
    if df.empty or rfm.empty:
        return recs
    seg = rfm_mod.segment_summary(rfm).set_index("segment")
    total_rev, total_cust = seg["total_revenue"].sum(), seg["customers"].sum()

    def row(name: str):
        return seg.loc[name] if name in seg.index else None

    # Loyalty programme for champions (+ concentration risk)
    ch = row("Champions")
    if ch is not None:
        recs.append(Recommendation(
            "Loyalty", "High",
            f"Champions are {ch.pct_customers:.1f}% of customers ({int(ch.customers):,}) but generate {ch.pct_revenue:.1f}% of "
            f"revenue ({_money(ch.total_revenue, currency)}); they last bought {ch.avg_recency_days:.0f} days ago on average "
            f"and have placed {ch.avg_frequency:.1f} orders each.",
            "Launch a tiered loyalty programme with early access, free shipping and referral rewards for this group; "
            "assign them to a VIP service queue and protect them from discount fatigue."))

    # Retention for at-risk / can't lose
    risk = [r for r in (row("At Risk"), row("Can't Lose Them")) if r is not None]
    if risk:
        n = sum(int(r.customers) for r in risk)
        rev = sum(r.total_revenue for r in risk)
        top = rfm[rfm["segment"].isin(["At Risk", "Can't Lose Them"])].nlargest(10, "monetary")
        recs.append(Recommendation(
            "Retention", "High" if rev / total_rev > 0.10 else "Medium",
            f"{n:,} customers ({n / total_cust * 100:.1f}%) are 'At Risk' or 'Can't Lose Them' and account for "
            f"{rev / total_rev * 100:.1f}% of historical revenue ({_money(rev, currency)}). Their average recency is "
            f"{sum(r.avg_recency_days * r.customers for r in risk) / n:.0f} days.",
            f"Start a personal win-back campaign (email + offer) with the top 10 by value first "
            f"(combined spend {_money(top['monetary'].sum(), currency)}); download the list from the Customer Insights page."))

    # Re-engagement of lost / hibernating
    lost = [r for r in (row("Lost Customers"), row("Hibernating")) if r is not None]
    if lost:
        n = sum(int(r.customers) for r in lost)
        rev = sum(r.total_revenue for r in lost)
        recs.append(Recommendation(
            "Re-engagement", "Medium",
            f"{n:,} customers ({n / total_cust * 100:.1f}%) are Hibernating or Lost, with {_money(rev, currency)} of past spend "
            f"({rev / total_rev * 100:.1f}% of revenue).",
            "Run a low-cost, one-shot 'we miss you' sequence with a time-limited offer; suppress customers who do not "
            "respond after two attempts to avoid wasted marketing spend."))

    # Conversion of new customers to repeat buyers
    new = row("New Customers")
    kp = metrics.kpis(df)
    if new is not None:
        recs.append(Recommendation(
            "Conversion", "High" if kp["repeat_rate"] < 60 else "Medium",
            f"{int(new.customers):,} recent first-time buyers exist; overall repeat-purchase rate is {kp['repeat_rate']:.1f}%.",
            "Trigger a second-purchase journey (welcome series, replenishment reminder, 10-14 day follow-up incentive) "
            "- the cheapest lever for moving New Customers into Potential Loyalists."))

    # Retention curve from cohorts
    curve = cohort.average_retention_curve(cohort.cohort_counts(df))
    if len(curve) > 3:
        m1 = curve.loc[curve["months_since"] == 1, "retention_pct"]
        m3 = curve.loc[curve["months_since"] == 3, "retention_pct"]
        if len(m1) and len(m3):
            recs.append(Recommendation(
                "Retention", "High" if m1.iloc[0] < 30 else "Medium",
                f"Only {m1.iloc[0]:.1f}% of customers return in the month after acquisition and {m3.iloc[0]:.1f}% in month 3.",
                "Focus onboarding and post-purchase communication on the first 30 days, where the largest drop-off occurs."))

    # Cross-sell: categories most bought by champions / loyal that others under-index on
    top_seg = df[df["segment"].isin(["Champions", "Loyal Customers"])] if "segment" in df else df.iloc[0:0]
    if not top_seg.empty:
        share_top = top_seg.groupby("category")["revenue"].sum() / top_seg["revenue"].sum()
        share_rest = df.drop(top_seg.index).groupby("category")["revenue"].sum()
        share_rest = share_rest / share_rest.sum()
        lift = (share_top / share_rest).dropna().sort_values(ascending=False)
        if len(lift):
            cat = lift.index[0]
            recs.append(Recommendation(
                "Cross-sell / Upsell", "Medium",
                f"Champions and Loyal customers over-index on '{cat}' ({share_top[cat] * 100:.1f}% of their spend vs "
                f"{share_rest[cat] * 100:.1f}% for other customers; {lift.iloc[0]:.2f}x).",
                f"Promote '{cat}' bundles to Potential Loyalists and Promising Customers as a path to higher-value baskets."))
        aov_top = metrics.kpis(top_seg)["aov"]
        aov_all = kp["aov"]
        recs.append(Recommendation(
            "Cross-sell / Upsell", "Low",
            f"Average order value is {_money(aov_all, currency)} overall vs {_money(aov_top, currency)} for Champions/Loyal customers.",
            "Use free-shipping thresholds and 'frequently bought together' prompts set slightly above the overall AOV to lift basket size."))

    # Acquisition: country concentration
    ctry = metrics.revenue_by_country(df)
    if len(ctry) > 1:
        lead = ctry.iloc[0]
        rpc = ctry.assign(rev_per_cust=ctry["revenue"] / ctry["customers"])
        rpc = rpc[rpc["customers"] >= 20].sort_values("rev_per_cust", ascending=False)
        txt = (f"{lead['country']} contributes {lead['revenue_share_pct']:.1f}% of revenue.")
        if len(rpc):
            b = rpc.iloc[0]
            txt += f" '{b['country']}' has the highest revenue per customer ({_money(b['rev_per_cust'], currency)}) among markets with 20+ customers."
        recs.append(Recommendation(
            "Acquisition", "Medium", txt,
            "Reduce dependence on the lead market by testing paid acquisition and localised offers in the highest "
            "revenue-per-customer markets."))

    # Seasonality
    by_month, _ = metrics.seasonality(df)
    if len(by_month) >= 6:
        peak = by_month.sort_values("avg_monthly_revenue", ascending=False).iloc[0]
        low = by_month.sort_values("avg_monthly_revenue").iloc[0]
        recs.append(Recommendation(
            "Acquisition", "Low",
            f"Revenue peaks in {peak['month_name']} ({_money(peak['avg_monthly_revenue'], currency)} on average) and is lowest in "
            f"{low['month_name']} ({_money(low['avg_monthly_revenue'], currency)}).",
            f"Concentrate acquisition spend and stock ahead of {peak['month_name']}; use {low['month_name']} for retention and "
            "re-engagement campaigns when demand is naturally soft."))
    order = {"High": 0, "Medium": 1, "Low": 2}
    return sorted(recs, key=lambda r: order[r.priority])
