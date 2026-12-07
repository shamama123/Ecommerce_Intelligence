-- One row per customer: recency, 365-day frequency and 365-day monetary value.
-- Why: these three numbers are the input to RFM scoring and clustering. Frequency and
-- monetary value use the same window (D-013); gift cards are included (D-007).
-- Objective: Objective 3 (RFM and segmentation).
WITH orders AS (
    SELECT customer_id, order_date, SUM(line_value) AS order_value
    FROM purchase_lines
    WHERE order_date <= :cutoff
    GROUP BY customer_id, order_date
)
SELECT c.customer_id,
       CAST(julianday(:cutoff) - julianday(c.last_order) AS INTEGER) AS recency_days,
       COUNT(CASE WHEN o.order_date > date(:cutoff, '-365 days') THEN 1 END) AS frequency_365,
       ROUND(COALESCE(SUM(CASE WHEN o.order_date > date(:cutoff, '-365 days')
                               THEN o.order_value END), 0), 2) AS monetary_365,
       c.first_order > date(:cutoff, '-365 days') AS partial_window
FROM customer_summary AS c
JOIN orders AS o ON o.customer_id = c.customer_id
GROUP BY c.customer_id
ORDER BY c.customer_id;