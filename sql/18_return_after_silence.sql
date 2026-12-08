-- After a silence of at least N days, how often did the customer return?
-- Why: churn is a behavioural proxy (D-001). The data should tell us how long a silence
-- has to be before a return becomes unusual, and so how long the label window should be.
-- Closed gaps lie between two orders; the open gap runs from the last order to the cutoff
-- and may still end in a return, so the returned share is a lower bound.
-- Objective: Objective 4 (churn definition) and Objective 6 (label design).
WITH orders AS (
    SELECT DISTINCT customer_id, order_date
    FROM purchase_lines
    WHERE order_date <= :cutoff
),
closed_gaps AS (
    SELECT customer_id,
           julianday(order_date)
             - julianday(LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date)) AS gap_days
    FROM orders
),
open_gaps AS (
    SELECT customer_id,
           julianday(:cutoff) - julianday(last_order) AS gap_days
    FROM customer_summary
),
thresholds AS (
    SELECT 14 AS days
    UNION ALL SELECT 30
    UNION ALL SELECT 60
    UNION ALL SELECT 90
    UNION ALL SELECT 120
    UNION ALL SELECT 180
),
counts AS (
    SELECT t.days,
           (SELECT COUNT(*) FROM closed_gaps AS c WHERE c.gap_days >= t.days) AS closed_gaps,
           (SELECT COUNT(*) FROM open_gaps   AS o WHERE o.gap_days >= t.days) AS open_gaps
    FROM thresholds AS t
)
SELECT days,
       closed_gaps,
       open_gaps,
       ROUND(100.0 * closed_gaps / (closed_gaps + open_gaps), 1) AS pct_returned
FROM counts
ORDER BY days;