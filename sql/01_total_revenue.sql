-- Total revenue in the selected window/countries.
-- params: :start_date, :end_date, :countries
SELECT ROUND(COALESCE(SUM(oi.revenue), 0), 2) AS total_revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_date >= CAST(:start_date AS date)
  AND o.order_date <  CAST(:end_date AS date) + 1
  AND o.country = ANY(:countries);
