-- Which customer(s) have purchase lines after March 2023, long after the other histories end?
SELECT
    customer_id,
    COUNT(*)                          AS purchase_lines,
    MIN(order_date)                   AS first_line,
    MAX(order_date)                   AS last_line,
    SUM(order_date > '2022-10-31')    AS lines_after_cutoff,
    SUM(order_date > '2023-03-31')    AS lines_after_march_2023,
    ROUND(SUM(line_value), 2)         AS total_value
FROM purchase_lines
GROUP BY customer_id
HAVING MAX(order_date) > '2023-03-31';