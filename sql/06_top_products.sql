-- Top-selling products by revenue. params: :start_date, :end_date, :countries, :top_n
SELECT p.product_id,
       p.description,
       p.category,
       SUM(oi.quantity)            AS units_sold,
       ROUND(SUM(oi.revenue), 2)   AS revenue,
       COUNT(DISTINCT o.order_id)  AS orders
FROM order_items oi
JOIN orders   o ON o.order_id   = oi.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.order_date >= CAST(:start_date AS date)
  AND o.order_date <  CAST(:end_date AS date) + 1
  AND o.country = ANY(:countries)
GROUP BY p.product_id, p.description, p.category
ORDER BY revenue DESC
LIMIT :top_n;
