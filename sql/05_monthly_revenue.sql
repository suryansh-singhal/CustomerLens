-- Monthly revenue, orders and month-over-month growth. params: :start_date, :end_date, :countries
WITH monthly AS (
    SELECT DATE_TRUNC('month', o.order_date)::date AS month,
           SUM(oi.revenue)                          AS revenue,
           COUNT(DISTINCT o.order_id)               AS orders,
           COUNT(DISTINCT o.customer_id)            AS active_customers
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_date >= CAST(:start_date AS date)
      AND o.order_date <  CAST(:end_date AS date) + 1
      AND o.country = ANY(:countries)
    GROUP BY 1
)
SELECT month,
       ROUND(revenue, 2) AS revenue,
       orders,
       active_customers,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 1) AS mom_growth_pct
FROM monthly
ORDER BY month;
