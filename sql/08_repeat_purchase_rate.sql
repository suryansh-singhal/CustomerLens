-- Repeat purchase rate = customers with >= 2 orders / customers with >= 1 order.
-- params: :start_date, :end_date, :countries
WITH per_customer AS (
    SELECT o.customer_id, COUNT(DISTINCT o.order_id) AS orders
    FROM orders o
    WHERE o.order_date >= CAST(:start_date AS date)
      AND o.order_date <  CAST(:end_date AS date) + 1
      AND o.country = ANY(:countries)
    GROUP BY o.customer_id
)
SELECT COUNT(*)                                        AS customers,
       COUNT(*) FILTER (WHERE orders >= 2)             AS repeat_customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE orders >= 2) / NULLIF(COUNT(*), 0), 2) AS repeat_purchase_rate_pct
FROM per_customer;
