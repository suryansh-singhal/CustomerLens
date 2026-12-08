-- Monthly acquisition-cohort retention (long format).
-- Cohort = month of a customer's first order. months_since = whole calendar months after that.
-- params: :countries (cohorts are built on full history of the selected countries)
WITH customer_orders AS (
    SELECT o.customer_id, DATE_TRUNC('month', o.order_date)::date AS order_month
    FROM orders o
    WHERE o.country = ANY(:countries)
    GROUP BY o.customer_id, DATE_TRUNC('month', o.order_date)
),
cohorts AS (
    SELECT customer_id, MIN(order_month) AS cohort_month
    FROM customer_orders GROUP BY customer_id
),
activity AS (
    SELECT c.cohort_month,
           (EXTRACT(YEAR FROM age(co.order_month, c.cohort_month)) * 12
            + EXTRACT(MONTH FROM age(co.order_month, c.cohort_month)))::int AS months_since,
           COUNT(DISTINCT co.customer_id) AS active_customers
    FROM customer_orders co
    JOIN cohorts c ON c.customer_id = co.customer_id
    GROUP BY 1, 2
)
SELECT a.cohort_month,
       a.months_since,
       a.active_customers,
       ROUND(100.0 * a.active_customers / FIRST_VALUE(a.active_customers)
             OVER (PARTITION BY a.cohort_month ORDER BY a.months_since), 1) AS retention_pct
FROM activity a
ORDER BY a.cohort_month, a.months_since;
