-- Frequency per customer under three look-back windows (180, 365 and 730 days).
-- Why: tests whether the 365-day choice in D-013 changes who counts as high-frequency.
-- Objective: Objective 3 (RFM frequency); a sensitivity check on a decision.
WITH orders AS (
    SELECT DISTINCT customer_id, order_date
    FROM purchase_lines
    WHERE order_date <= :cutoff
)
SELECT c.customer_id,
       COUNT(CASE WHEN o.order_date > date(:cutoff, '-180 days') THEN 1 END) AS freq_180,
       COUNT(CASE WHEN o.order_date > date(:cutoff, '-365 days') THEN 1 END) AS freq_365,
       COUNT(CASE WHEN o.order_date > date(:cutoff, '-730 days') THEN 1 END) AS freq_730
FROM customer_summary AS c
JOIN orders AS o ON o.customer_id = c.customer_id
GROUP BY c.customer_id
ORDER BY c.customer_id;