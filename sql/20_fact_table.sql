-- Denormalised fact table used by the dashboard (one row per order line).
SELECT oi.order_id,
       o.customer_id,
       o.order_date,
       oi.product_id,
       p.description,
       p.category,
       oi.quantity,
       oi.unit_price,
       o.country,
       oi.revenue,
       r.segment,
       r.kmeans_cluster
FROM order_items oi
JOIN orders   o ON o.order_id   = oi.order_id
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN rfm_scores r ON r.customer_id = o.customer_id
ORDER BY o.order_date, oi.order_id;
