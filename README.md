# CustomerLens – Customer Segmentation & RFM Analysis

[![CI](https://github.com/suryansh-singhal/CustomerLens/actions/workflows/ci.yml/badge.svg)](https://github.com/suryansh-singhal/CustomerLens/actions/workflows/ci.yml)

End-to-end customer analytics: synthetic e-commerce data → cleaning pipeline → PostgreSQL → SQL analytics →
RFM segmentation (+ K-Means comparison) → interactive Streamlit dashboard with data-driven recommendations.

> **Data is synthetic.** `src/data/generate.py` creates ~26k raw order lines for 1,200 customers (2023–2024) with a
> fixed seed (`RANDOM_SEED=42`), so results are reproducible. Realistic defects are injected on purpose: guest orders,
> duplicates, cancellations, zero/negative quantity and price, missing descriptions/amounts, mixed date formats, messy country text.

## Screenshots

![Executive Overview](docs/screenshots/01_executive_overview.png)
*Revenue, orders, customers, AOV and repeat rate with the monthly trend.*

![Customer share vs revenue share](docs/screenshots/03_customer_vs_revenue_share.png)
*Champions are 27% of customers but generate 83% of revenue.*

| Segmentation | K-Means validation |
|---|---|
| ![Segments](docs/screenshots/02_segment_distribution.png) | ![K-Means](docs/screenshots/08_kmeans_clustering.png) |

| Cohort retention | Recommendations |
|---|---|
| ![Cohorts](docs/screenshots/04_cohort_retention.png) | ![Recs](docs/screenshots/06_recommendations.png) |

| Customer insights | SQL analytics |
|---|---|
| ![Insights](docs/screenshots/05_customer_insights.png) | ![SQL](docs/screenshots/07_sql_analytics.png) |

## Stack
Python · Pandas/NumPy · PostgreSQL + SQLAlchemy · Plotly · Streamlit · scikit-learn · Pytest · Docker Compose

## Key results (synthetic data)
- Cleaned 26,042 raw rows → 22,690 valid order lines (5,677 orders, 1,166 customers, $463k revenue)
- Champions are 27% of customers but generate 83% of revenue
- Repeat purchase rate: 61%; average order value: $81.57
- K-Means (k=3) agrees with RFM on broad value tiers, while RFM adds recency-based, actionable segments

## Quick start

```bash
git clone https://github.com/suryansh-singhal/CustomerLens.git
cd CustomerLens
```

### Option A – Docker (everything)
```bash
docker compose up --build        # → http://localhost:8501
```

### Option B – local Python + Dockerised PostgreSQL
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
docker compose up -d db                                 # start PostgreSQL
python -m scripts.run_pipeline                          # generate → clean → RFM → load DB
python -m scripts.run_sql_reports                       # (optional) run all sql/*.sql, saves CSVs
streamlit run app.py                                    # → http://localhost:8501
pytest                                                  # run tests
```
No PostgreSQL? Run `python -m scripts.run_pipeline --skip-db`, then start the app with
`DATA_SOURCE=csv streamlit run app.py` (macOS/Linux) or `$env:DATA_SOURCE="csv"; streamlit run app.py` (Windows PowerShell).

## Project layout
```
app.py                     Executive Overview (entry point)
pages/                     Segmentation · Customer Insights · Product & Sales · Cohort & Retention · Recommendations · SQL Analytics
src/data/                  generate.py (synthetic data) · clean.py (pipeline + report) · access.py (DB/CSV loader)
src/database/              connection.py (engine, SQL file runner) · loader.py (schema + bulk load)
src/analytics/             metrics · rfm · clustering · cohort · recommendations
src/visualization/         charts.py (Plotly) · ui.py (filters, caching, downloads)
sql/                       00_schema.sql, 01–11 analytics queries, 20_fact_table.sql
scripts/                   run_pipeline.py · run_sql_reports.py
tests/                     cleaning, RFM, K-Means, metrics, cohort, recommendations, dashboard smoke tests
```

## Database
`customers` · `products` · `orders` · `order_items` · `rfm_scores` with primary keys, foreign keys, CHECK constraints and indexes
(`sql/00_schema.sql`). Analytics queries (`sql/01–11`) use bound parameters (`:start_date`, `:end_date`, `:countries`, `:top_n`)
and cover revenue, orders, customers, AOV, monthly trend (with `LAG`), top products/customers, repeat rate, purchase frequency,
revenue by country, and cohort retention (CTEs + window functions).

## Cleaning decisions (see `src/data/clean.py`, summarised in the dashboard)
Invalid dates dropped · exact duplicates removed · cancellations ("C" invoices) removed together with the original invoice ·
guest rows (no customer) dropped · quantity ≤ 0 / price ≤ 0 dropped · missing description/category filled from the product's
mode · revenue recomputed as quantity × price (raw amount not trusted).

## RFM method
Recency = days since last order (snapshot = last order date + 1), Frequency = distinct orders, Monetary = total revenue.
Each is scored 1–5 with 20/40/60/80th percentile cut-points; **ties share a score** (rank-based bucketing would split equal
order counts arbitrarily). Segments are assigned by ordered rules (first match wins):

| Segment | Rule | Segment | Rule |
|---|---|---|---|
| Champions | R≥4, F≥4, M≥4 | New Customers | R≥4, F=1 |
| Can't Lose Them | R≤2, F≥4, M≥4 | Potential Loyalists | R≥4, F∈{2,3} |
| Loyal Customers | R≥3, F≥4 | Promising Customers | R=3, F≤2 |
| At Risk | R≤2, F≥3 | Needing Attention | R=3, F=3 |
| Hibernating | R=2, F≤2 | Lost Customers | R=1, F≤2 (remainder) |

**K-Means (secondary):** log1p → StandardScaler → k chosen by silhouette (3–6) with an elbow plot, clusters ranked by spend,
compared to RFM with a cross-tab and adjusted Rand index. RFM is preferred for campaigns because its rules are readable and
stable; clusters shift with the data and need profiling before they can be named.

## Design notes
* RFM is computed once on the full history and stored in `rfm_scores`; dashboard filters slice transactions/customers.
* Recommendations (`src/analytics/recommendations.py`) are generated from computed numbers; which ones appear depends on the data.
* Configuration is via environment variables (`.env.example`); no paid services or credentials are needed.
