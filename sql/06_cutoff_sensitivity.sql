-- Do headline KPIs change if the observation window ends earlier?
WITH cutoffs AS (
    SELECT '2022-08-31' AS cutoff
    UNION ALL SELECT '2022-09-30'
    UNION ALL SELECT '2022-10-31'
),
orders AS (
    SELECT
        c.cutoff,
        p.customer_id,
        p.order_date,
        SUM(p.line_value) AS order_value
    FROM cutoffs AS c
    JOIN purchase_lines AS p ON p.order_date <= c.cutoff
    GROUP BY c.cutoff, p.customer_id, p.order_date
),
per_customer AS (
    SELECT cutoff, customer_id, COUNT(*) AS orders, SUM(order_value) AS revenue
    FROM orders
    GROUP BY cutoff, customer_id
)
SELECT
    cutoff,
    COUNT(*)                                       AS customers,
    SUM(orders)                                    AS orders,
    ROUND(SUM(revenue), 0)                         AS revenue,
    ROUND(SUM(revenue) / SUM(orders), 2)           AS avg_order_value,
    ROUND(1.0 * SUM(orders) / COUNT(*), 1)         AS orders_per_customer,
    ROUND(100.0 * SUM(orders >= 2) / COUNT(*), 1)  AS repeat_rate_pct
FROM per_customer
GROUP BY cutoff
ORDER BY cutoff;