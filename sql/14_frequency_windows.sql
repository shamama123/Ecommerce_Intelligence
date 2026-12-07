-- Compare four look-back windows for purchase frequency.
-- Why: lifetime order counts mix behaviour with observation time. A fixed window ending
-- at the cutoff judges every customer over the same period (before choosing one, D-013).
-- Objective: Objective 3 (RFM frequency) and Objective 6 (churn features).
WITH orders AS (
    SELECT DISTINCT customer_id, order_date
    FROM purchase_lines
    WHERE order_date <= :cutoff
),
windows AS (
    SELECT 90 AS days
    UNION ALL SELECT 180
    UNION ALL SELECT 365
    UNION ALL SELECT 730
),
per_customer AS (
    SELECT c.customer_id,
           w.days,
           COUNT(o.order_date) AS orders_in_window
    FROM customer_summary AS c
    CROSS JOIN windows AS w
    LEFT JOIN orders AS o
           ON o.customer_id = c.customer_id
          AND o.order_date > date(:cutoff, '-' || w.days || ' days')
    GROUP BY c.customer_id, w.days
)
SELECT days,
       COUNT(*)                                                  AS customers,
       SUM(orders_in_window = 0)                                 AS no_orders,
       ROUND(100.0 * SUM(orders_in_window = 0) / COUNT(*), 1)    AS pct_no_orders,
       ROUND(AVG(orders_in_window), 1)                           AS avg_orders,
       MAX(orders_in_window)                                     AS max_orders
FROM per_customer
GROUP BY days
ORDER BY days;