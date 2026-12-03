-- How many purchase lines share one customer and one date?
WITH per_day AS (
    SELECT
        customer_id,
        order_date,
        COUNT(*)                       AS lines,
        COUNT(DISTINCT shipping_state) AS states
    FROM purchase_lines
    GROUP BY customer_id, order_date
)
SELECT
    COUNT(*)                                       AS customer_days,
    ROUND(AVG(lines), 2)                           AS avg_lines_per_day,
    MAX(lines)                                     AS max_lines_per_day,
    ROUND(100.0 * SUM(lines = 1) / COUNT(*), 1)    AS pct_single_line_days,
    SUM(states > 1)                                AS days_with_several_states
FROM per_day;