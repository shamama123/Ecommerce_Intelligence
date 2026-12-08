-- Churn rate by reference month and year (rows of the churn_snapshots table).
-- Why: checks seasonality before modelling. A model could learn the calendar month
-- instead of customer behaviour, and the temporal test period covers different months.
-- Objective: Objective 4 (inactivity patterns) and Objective 6 (validation design).
SELECT substr(ref_date, 6, 2) AS ref_month,
       ROUND(100.0 * AVG(CASE WHEN ref_date < '2020' THEN churned END), 1) AS y2019,
       ROUND(100.0 * AVG(CASE WHEN ref_date >= '2020' AND ref_date < '2021' THEN churned END), 1) AS y2020,
       ROUND(100.0 * AVG(CASE WHEN ref_date >= '2021' AND ref_date < '2022' THEN churned END), 1) AS y2021,
       ROUND(100.0 * AVG(CASE WHEN ref_date >= '2022' THEN churned END), 1) AS y2022
FROM churn_snapshots
GROUP BY ref_month
ORDER BY ref_month;
