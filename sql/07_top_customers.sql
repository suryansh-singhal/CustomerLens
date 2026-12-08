-- Top customers by lifetime spend in the window, with their RFM segment.
-- params: :start_date, :end_date, :countries, :top_n
SELECT o.customer_id,
       MAX(r.segment)                       AS segment,
       COUNT(DISTINCT o.order_id)           AS orders,
       ROUND(SUM(oi.revenue), 2)            AS total_spend,
       MAX(o.order_date)::date              AS last_order_date
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
LEFT JOIN rfm_scores r ON r.customer_id = o.customer_id
WHERE o.order_date >= CAST(:start_date AS date)
  AND o.order_date <  CAST(:end_date AS date) + 1
  AND o.country = ANY(:countries)
GROUP BY o.customer_id
ORDER BY total_spend DESC
LIMIT :top_n;
