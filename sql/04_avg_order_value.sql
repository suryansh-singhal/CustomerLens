-- Average order value = revenue / distinct orders. params: :start_date, :end_date, :countries
WITH order_totals AS (
    SELECT o.order_id, SUM(oi.revenue) AS order_value
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_date >= CAST(:start_date AS date)
      AND o.order_date <  CAST(:end_date AS date) + 1
      AND o.country = ANY(:countries)
    GROUP BY o.order_id
)
SELECT ROUND(AVG(order_value), 2) AS avg_order_value,
       ROUND(CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY order_value) AS numeric), 2) AS median_order_value
FROM order_totals;
