-- Revenue, orders, customers and revenue share by country. params: :start_date, :end_date, :countries
SELECT o.country,
       ROUND(SUM(oi.revenue), 2)                           AS revenue,
       COUNT(DISTINCT o.order_id)                          AS orders,
       COUNT(DISTINCT o.customer_id)                       AS customers,
       ROUND(100.0 * SUM(oi.revenue) / SUM(SUM(oi.revenue)) OVER (), 1) AS revenue_share_pct
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_date >= CAST(:start_date AS date)
  AND o.order_date <  CAST(:end_date AS date) + 1
  AND o.country = ANY(:countries)
GROUP BY o.country
ORDER BY revenue DESC;
