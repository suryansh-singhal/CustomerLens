-- Customers who placed at least one order in the window. params: :start_date, :end_date, :countries
SELECT COUNT(DISTINCT o.customer_id) AS total_customers
FROM orders o
WHERE o.order_date >= CAST(:start_date AS date)
  AND o.order_date <  CAST(:end_date AS date) + 1
  AND o.country = ANY(:countries);
