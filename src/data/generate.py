"""Reproducible SYNTHETIC e-commerce transaction generator (fixed seed).

The data is entirely synthetic (no real customers). It deliberately contains realistic
quality issues so the cleaning pipeline has real work to do:
guest orders (missing customer), exact duplicate rows, cancelled orders ("C" invoices
with negative quantities), zero/negative quantities and prices, missing descriptions,
missing transaction amounts, inconsistent country text and mixed date formats.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import RAW_FILE, get_settings

logger = logging.getLogger(__name__)

START = pd.Timestamp("2023-01-01")
END = pd.Timestamp("2024-12-31")
HORIZON_DAYS = (END - START).days

CATEGORIES: dict[str, tuple[list[str], list[str]]] = {
    "Home Decor": (["Vintage", "Rustic", "Modern", "Ceramic", "Glass"], ["Candle Holder", "Photo Frame", "Wall Clock", "Vase", "Cushion Cover"]),
    "Kitchen": (["Enamel", "Bamboo", "Stainless", "Retro", "Floral"], ["Mug", "Tea Set", "Cake Tin", "Chopping Board", "Storage Jar"]),
    "Stationery": (["Pastel", "Leather", "Recycled", "Gold", "Dotted"], ["Notebook", "Pen Set", "Planner", "Sticker Pack", "Pencil Case"]),
    "Toys & Games": (["Wooden", "Classic", "Jumbo", "Mini", "Magnetic"], ["Puzzle", "Spinning Top", "Building Blocks", "Card Game", "Doll House"]),
    "Gifts": (["Personalised", "Luxury", "Boxed", "Handmade", "Festive"], ["Gift Set", "Keyring", "Soap Bundle", "Jewellery Box", "Greeting Cards"]),
    "Garden": (["Cast Iron", "Hanging", "Solar", "Woven", "Terracotta"], ["Planter", "Lantern", "Bird Feeder", "Watering Can", "Garden Tools"]),
    "Bags & Accessories": (["Canvas", "Jute", "Quilted", "Striped", "Foldable"], ["Tote Bag", "Purse", "Backpack", "Scarf", "Lunch Bag"]),
    "Seasonal": (["Christmas", "Easter", "Halloween", "Summer", "Winter"], ["Bunting", "Ornament Set", "Wreath", "Table Runner", "Fairy Lights"]),
}

COUNTRIES = ["United Kingdom", "Germany", "France", "Netherlands", "Spain", "Ireland", "Australia", "United States", "Norway", "Belgium"]
COUNTRY_W = np.array([0.52, 0.09, 0.09, 0.06, 0.05, 0.05, 0.05, 0.04, 0.03, 0.02])

# Month-of-year demand multiplier (Q4 peak -> visible seasonality)
SEASON = {1: 0.7, 2: 0.7, 3: 0.8, 4: 0.8, 5: 0.9, 6: 0.9, 7: 0.9, 8: 0.9, 9: 1.1, 10: 1.3, 11: 1.6, 12: 1.5}

# archetype: (share, mean gap days, mean lifetime days or None, mean extra items, mean extra qty)
ARCHETYPES = {
    "loyal": (0.20, 22.0, None, 3.5, 3.0),
    "regular": (0.35, 50.0, 300.0, 2.5, 1.5),
    "occasional": (0.30, 120.0, 220.0, 2.0, 1.0),
    "one_time": (0.15, 0.0, 0.0, 2.0, 1.0),
}


def build_catalog(rng: np.random.Generator, n_products: int = 320) -> pd.DataFrame:
    """Create a product catalogue with category, price and a long-tail popularity weight."""
    rows = []
    cats = list(CATEGORIES)
    for i in range(n_products):
        cat = cats[i % len(cats)]
        adjs, nouns = CATEGORIES[cat]
        name = f"{adjs[rng.integers(len(adjs))]} {nouns[rng.integers(len(nouns))]} {chr(65 + (i // len(cats)) % 26)}"
        price = float(np.round(np.clip(rng.lognormal(1.6, 0.7), 0.65, 55.0), 2))
        rows.append((f"P{10000 + i}", name.upper(), cat, price))
    cat_df = pd.DataFrame(rows, columns=["stock_code", "description", "category", "base_price"])
    ranks = rng.permutation(n_products) + 1
    cat_df["popularity"] = 1.0 / ranks**0.8
    cat_df["popularity"] /= cat_df["popularity"].sum()
    return cat_df


def _simulate_orders(rng: np.random.Generator, n_customers: int) -> pd.DataFrame:
    """Simulate (customer, datetime) order events using behavioural archetypes."""
    names = list(ARCHETYPES)
    shares = np.array([ARCHETYPES[n][0] for n in names])
    events: list[tuple[int, str, str, pd.Timestamp]] = []
    for idx in range(n_customers):
        cid = 10001 + idx
        arch = names[rng.choice(len(names), p=shares)]
        _, gap, life, _, _ = ARCHETYPES[arch]
        country = COUNTRIES[rng.choice(len(COUNTRIES), p=COUNTRY_W)]
        acq = int(rng.beta(1.0, 1.7) * (HORIZON_DAYS - 20))
        lifetime = HORIZON_DAYS if life is None else (0 if life == 0 else rng.exponential(life))
        t = float(acq)
        stop = min(HORIZON_DAYS, acq + lifetime)
        first = True
        while t <= stop:
            day = START + pd.Timedelta(days=t)
            if first or rng.random() < SEASON[day.month] / 1.6:
                hour, minute = int(rng.integers(8, 19)), int(rng.integers(0, 60))
                events.append((cid, arch, country, day.normalize() + pd.Timedelta(hours=hour, minutes=minute)))
                first = False
            if gap == 0:
                break
            t += max(1.0, rng.exponential(gap))
    ev = pd.DataFrame(events, columns=["customer_id", "archetype", "country", "order_date"])
    return ev.sort_values(["order_date", "customer_id"]).reset_index(drop=True)


def generate_transactions(n_customers: int | None = None, seed: int | None = None) -> pd.DataFrame:
    """Generate the raw (dirty) transaction table. Same seed => identical output."""
    settings = get_settings()
    n_customers = n_customers or settings.n_customers
    seed = settings.seed if seed is None else seed
    rng = np.random.default_rng(seed)

    catalog = build_catalog(rng)
    orders = _simulate_orders(rng, n_customers)
    orders["invoice_no"] = [f"{500000 + i}" for i in range(len(orders))]

    lines = []
    for o in orders.itertuples(index=False):
        extra_items, extra_qty = ARCHETYPES[o.archetype][3], ARCHETYPES[o.archetype][4]
        n_items = min(1 + int(rng.poisson(extra_items)), 12)
        picks = rng.choice(len(catalog), size=n_items, replace=False, p=catalog["popularity"].to_numpy())
        for p in picks:
            prod = catalog.iloc[p]
            qty = 1 + int(rng.poisson(extra_qty))
            promo = 0.9 if rng.random() < 0.05 else 1.0
            lines.append((o.invoice_no, o.customer_id, o.order_date, prod.stock_code, prod.description,
                          prod.category, qty, round(prod.base_price * promo, 2), o.country))
    df = pd.DataFrame(lines, columns=["invoice_no", "customer_id", "invoice_date", "stock_code", "description",
                                      "category", "quantity", "unit_price", "country"])
    df["transaction_amount"] = (df["quantity"] * df["unit_price"]).round(2)
    return _inject_quality_issues(df, rng)


def _inject_quality_issues(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Corrupt a copy of clean data in realistic ways."""
    df = df.copy()
    df["customer_id"] = df["customer_id"].astype("float64")
    inv = df["invoice_no"].unique()

    # 1) cancelled orders: a "C"+original invoice with negative quantities, a few days later
    cancelled = rng.choice(inv, size=int(0.04 * len(inv)), replace=False)
    canc = df[df["invoice_no"].isin(cancelled)].copy()
    canc["invoice_no"] = "C" + canc["invoice_no"]
    canc["invoice_date"] = canc["invoice_date"] + pd.to_timedelta(rng.integers(1, 6, size=len(canc)), unit="D")
    canc["quantity"] = -canc["quantity"]
    canc["transaction_amount"] = -canc["transaction_amount"]

    # 2) guest orders: whole invoice has no customer id
    guests = rng.choice(inv, size=int(0.03 * len(inv)), replace=False)
    df.loc[df["invoice_no"].isin(guests), "customer_id"] = np.nan

    df = pd.concat([df, canc], ignore_index=True)
    n = len(df)

    # 3) invalid quantities / prices (not cancellations)
    q_idx = rng.choice(n, size=int(0.006 * n), replace=False)
    df.loc[q_idx, "quantity"] = rng.choice([0, -1, -3], size=len(q_idx))
    p_idx = rng.choice(n, size=int(0.006 * n), replace=False)
    df.loc[p_idx, "unit_price"] = rng.choice([0.0, -1.0, np.nan], size=len(p_idx))

    # 4) missing descriptions / categories / transaction amounts
    df.loc[rng.choice(n, size=int(0.02 * n), replace=False), "description"] = np.nan
    df.loc[rng.choice(n, size=int(0.01 * n), replace=False), "category"] = np.nan
    df.loc[rng.choice(n, size=int(0.01 * n), replace=False), "transaction_amount"] = np.nan

    # 5) inconsistent country text
    c_idx = rng.choice(n, size=int(0.02 * n), replace=False)
    df.loc[c_idx, "country"] = df.loc[c_idx, "country"].str.lower().apply(lambda s: f" {s} ")

    # 6) mixed / invalid date formats
    dates = pd.to_datetime(df["invoice_date"])
    out = dates.dt.strftime("%Y-%m-%d %H:%M:%S")
    alt = rng.choice(n, size=int(0.05 * n), replace=False)
    out.loc[alt] = dates.loc[alt].dt.strftime("%d-%b-%Y %H:%M")
    out.loc[rng.choice(n, size=int(0.002 * n), replace=False)] = "not_a_date"
    df["invoice_date"] = out

    # 7) exact duplicate rows
    dup = df.sample(frac=0.01, random_state=int(rng.integers(1_000_000)))
    df = pd.concat([df, dup], ignore_index=True)
    return df.sample(frac=1.0, random_state=int(rng.integers(1_000_000))).reset_index(drop=True)


def write_raw(path: Path = RAW_FILE, **kwargs) -> pd.DataFrame:
    """Generate and save the raw CSV."""
    df = generate_transactions(**kwargs)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    logger.info("Wrote %s raw synthetic rows to %s", f"{len(df):,}", path)
    return df
