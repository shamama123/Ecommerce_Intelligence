-- How does the choice of label horizon change the churn rate and the share of "churners"
-- who actually return later?
-- Why: a short horizon labels temporary pauses as churn; a long one shortens the usable
-- timeline because the label must end by the cutoff (D-010). Reference date: 180 days
-- before the cutoff, so every horizon up to 180 days has complete follow-up.
-- Method: one grouped pass finds, per customer, the first order after the reference date
-- and the last order overall; each horizon is then a date comparison, not a new search.
-- Objective: Objective 4 (churn definition) and Objective 6 (label design).
WITH orders AS (
    SELECT DISTINCT customer_id, order_date
    FROM purchase_lines
    WHERE order_date <= :cutoff
),
reference AS (
    SELECT date(:cutoff, '-180 days') AS day
),
per_customer AS (
    SELECT o.customer_id,
           SUM(o.order_date <= r.day) AS orders_before,
           MIN(CASE WHEN o.order_date > r.day THEN o.order_date END) AS next_order,
           MAX(o.order_date) AS last_order
    FROM orders AS o
    CROSS JOIN reference AS r
    GROUP BY o.customer_id
    HAVING SUM(o.order_date <= r.day) >= 3
),
horizons AS (
    SELECT 60 AS days
    UNION ALL SELECT 90
    UNION ALL SELECT 120
    UNION ALL SELECT 180
),
outcomes AS (
    SELECT h.days,
           p.customer_id,
           (p.next_order IS NOT NULL
            AND p.next_order <= date(r.day, '+' || h.days || ' days')) AS ordered_in_horizon,
           (p.last_order > date(r.day, '+' || h.days || ' days'))      AS ordered_after_horizon
    FROM per_customer AS p
    CROSS JOIN reference AS r
    CROSS JOIN horizons AS h
)
SELECT days,
       COUNT(*)                                                       AS customers,
       SUM(1 - ordered_in_horizon)                                    AS churned,
       ROUND(100.0 * SUM(1 - ordered_in_horizon) / COUNT(*), 1)       AS pct_churned,
       SUM((1 - ordered_in_horizon) * ordered_after_horizon)          AS returned_later,
       ROUND(100.0 * SUM((1 - ordered_in_horizon) * ordered_after_horizon)
             / SUM(1 - ordered_in_horizon), 1)                        AS pct_of_churned_returned_later
FROM outcomes
GROUP BY days
ORDER BY days;
