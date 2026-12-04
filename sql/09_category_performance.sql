-- Revenue by product category inside the observation window (D-010).
-- Category belongs to a purchase line, so this is a line-level view, not an order-level one.
WITH window_lines AS (
    SELECT *
    FROM purchase_lines
    WHERE order_date <= '2022-10-31'
),
total AS (
    SELECT SUM(line_value) AS revenue
    FROM window_lines
)
SELECT
    category,
    COUNT(*)                    AS purchase_lines,
    COUNT(DISTINCT customer_id) AS customers,
    ROUND(SUM(line_value), 0)   AS revenue,
    ROUND(100.0 * SUM(line_value) / (SELECT revenue FROM total), 1) AS revenue_share_pct,
    ROUND(SUM(line_value) / COUNT(*), 2) AS avg_line_value
FROM window_lines
GROUP BY category
ORDER BY revenue DESC
LIMIT 15;