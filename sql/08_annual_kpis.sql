-- Yearly KPIs, January to October only, so every year covers the same months.
-- Observation window: D-010. Order = one customer on one date: D-011.
WITH orders AS (
    SELECT
        customer_id,
        order_date,
        SUM(line_value) AS order_value
    FROM purchase_lines
    WHERE order_date <= '2022-10-31'
      AND substr(order_date, 6, 5) <= '10-31'
    GROUP BY customer_id, order_date
),
yearly AS (
    SELECT
        substr(order_date, 1, 4)    AS year,
        COUNT(*)                    AS orders,
        COUNT(DISTINCT customer_id) AS active_customers,
        SUM(order_value)            AS revenue
    FROM orders
    GROUP BY year
)
SELECT
    year,
    orders,
    active_customers,
    ROUND(revenue, 0)                         AS revenue,
    ROUND(revenue / orders, 2)                AS avg_order_value,
    ROUND(1.0 * orders / active_customers, 1) AS orders_per_active_customer,
    ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY year))
          / LAG(revenue) OVER (ORDER BY year), 1) AS revenue_growth_pct
FROM yearly
ORDER BY year;