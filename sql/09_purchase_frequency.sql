-- Distribution of orders per customer, plus average days between consecutive orders.
-- params: :start_date, :end_date, :countries
WITH orders_f AS (
    SELECT o.customer_id, o.order_id, o.order_date
    FROM orders o
    WHERE o.order_date >= CAST(:start_date AS date)
      AND o.order_date <  CAST(:end_date AS date) + 1
      AND o.country = ANY(:countries)
),
per_customer AS (
    SELECT customer_id, COUNT(*) AS orders FROM orders_f GROUP BY customer_id
),
gaps AS (
    SELECT customer_id,
           EXTRACT(EPOCH FROM (order_date - LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date))) / 86400.0 AS gap_days
    FROM orders_f
)
SELECT CASE WHEN orders >= 10 THEN '10+' ELSE CAST(orders AS text) END AS orders_per_customer,
       COUNT(*)                                       AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_customers,
       ROUND(CAST((SELECT AVG(gap_days) FROM gaps) AS numeric), 1) AS avg_days_between_orders
FROM per_customer
GROUP BY 1
ORDER BY MIN(orders);
