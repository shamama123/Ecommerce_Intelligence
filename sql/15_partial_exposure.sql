-- How many customers have less than a full 365-day window of history?
-- Why: a fixed window only removes the exposure bias if almost everyone was observed
-- for the whole window (D-013).
-- Objective: Objective 3 (RFM frequency).
SELECT COUNT(*) AS customers,
       SUM(first_order > date(:cutoff, '-365 days')) AS first_order_inside_window,
       ROUND(100.0 * SUM(first_order > date(:cutoff, '-365 days')) / COUNT(*), 1) AS pct_inside_window
FROM customer_summary;