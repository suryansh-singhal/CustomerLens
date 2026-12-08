-- Total distinct orders. params: :start_date, :end_date, :countries
SELECT COUNT(*) AS total_orders
FROM orders o
WHERE o.order_date >= CAST(:start_date AS date)
  AND o.order_date <  CAST(:end_date AS date) + 1
  AND o.country = ANY(:countries);
