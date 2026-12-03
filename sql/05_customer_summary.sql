-- One row per customer, built from orders inside the observation window.
-- Observation window: D-010. Order = one customer on one date: D-011.
WITH params AS (
    SELECT '2022-10-31' AS cutoff
),
orders AS (
    SELECT
        customer_id,
        order_date,
        SUM(line_value) AS order_value,
        COUNT(*)        AS lines
    FROM purchase_lines
    WHERE order_date <= (SELECT cutoff FROM params)
    GROUP BY customer_id, order_date
)
SELECT
    customer_id,
    COUNT(*)                   AS orders,
    SUM(lines)                 AS purchase_lines,
    ROUND(SUM(order_value), 2) AS revenue,
    ROUND(AVG(order_value), 2) AS avg_order_value,
    MIN(order_date)            AS first_order,
    MAX(order_date)            AS last_order,
    CAST(julianday(MAX(order_date)) - julianday(MIN(order_date)) AS INTEGER) AS active_span_days
FROM orders
GROUP BY customer_id;