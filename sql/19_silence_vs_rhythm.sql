-- Who comes back in the 180 days after a reference date, by how long they had been silent?
-- Why: a fixed silence threshold mislabels temporary pauses as churn (sql/18). This is a
-- dry run of the real label design: features come from before the reference date, the
-- outcome from after it, and the follow-up ends at the cutoff (D-010).
-- The silence is measured absolutely (days) and relative to the customer's own average gap.
-- Only customers with at least 3 orders before the reference date have a measurable rhythm.
-- Objective: Objective 4 (churn definition) and Objective 6 (label design).
WITH orders AS (
    SELECT DISTINCT customer_id, order_date
    FROM purchase_lines
    WHERE order_date <= :cutoff
),
reference AS (
    SELECT date(:cutoff, '-180 days') AS day
),
history AS (
    SELECT o.customer_id,
           COUNT(*)          AS orders_before,
           MIN(o.order_date) AS first_before,
           MAX(o.order_date) AS last_before
    FROM orders AS o
    CROSS JOIN reference AS r
    WHERE o.order_date <= r.day
    GROUP BY o.customer_id
    HAVING COUNT(*) >= 3
),
features AS (
    SELECT h.customer_id,
           julianday(r.day) - julianday(h.last_before) AS silence_days,
           (julianday(h.last_before) - julianday(h.first_before))
               / (h.orders_before - 1) AS mean_gap_days,
           EXISTS (
               SELECT 1 FROM orders AS o2
               WHERE o2.customer_id = h.customer_id AND o2.order_date > r.day
           ) AS returned
    FROM history AS h
    CROSS JOIN reference AS r
),
labelled AS (
    SELECT returned,
           CASE WHEN silence_days < 14 THEN '1: under 14 days'
                WHEN silence_days < 30 THEN '2: 14 to 29 days'
                WHEN silence_days < 60 THEN '3: 30 to 59 days'
                WHEN silence_days < 90 THEN '4: 60 to 89 days'
                ELSE '5: 90 days or more' END AS absolute_silence,
           CASE WHEN silence_days / mean_gap_days < 1 THEN '1: under 1x own gap'
                WHEN silence_days / mean_gap_days < 2 THEN '2: 1 to 2x own gap'
                WHEN silence_days / mean_gap_days < 4 THEN '3: 2 to 4x own gap'
                WHEN silence_days / mean_gap_days < 8 THEN '4: 4 to 8x own gap'
                ELSE '5: 8x own gap or more' END AS relative_silence
    FROM features
)
SELECT 'absolute' AS measure, absolute_silence AS bucket,
       COUNT(*) AS customers, ROUND(100.0 * AVG(returned), 1) AS pct_returned
FROM labelled GROUP BY absolute_silence
UNION ALL
SELECT 'relative', relative_silence, COUNT(*), ROUND(100.0 * AVG(returned), 1)
FROM labelled GROUP BY relative_silence
UNION ALL
SELECT 'all', 'all customers', COUNT(*), ROUND(100.0 * AVG(returned), 1)
FROM labelled
ORDER BY 1, 2;