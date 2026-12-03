-- Monthly revenue, activity and month-over-month growth.
WITH monthly AS (
    SELECT
        substr(order_date, 1, 7)    AS month,
        SUM(line_value)             AS revenue,
        COUNT(*)                    AS purchase_lines,
        COUNT(DISTINCT customer_id) AS active_customers
    FROM purchase_lines
    GROUP BY month
)
SELECT
    month,
    ROUND(revenue, 2) AS revenue,
    purchase_lines,
    active_customers,
    ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
          / LAG(revenue) OVER (ORDER BY month), 1) AS growth_pct
FROM monthly
ORDER BY month;