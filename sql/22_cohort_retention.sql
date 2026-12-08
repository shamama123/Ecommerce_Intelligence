-- Cohort retention: of customers first seen in year C (January to October), what share is
-- active in year C+1, C+2, ...? Each year counts January to October only (D-010).
-- Why: tests whether newer customers stay as loyally as the established base. Customers
-- first seen in 2018 are not a real cohort (history starts at the left edge, D-001); they
-- are shown as the baseline. Cohorts are small, so shares are imprecise.
-- Objective: Objective 4 (cohort retention).
WITH flags AS (
    SELECT customer_id,
           MAX(substr(order_date, 1, 4) = '2018') AS y2018,
           MAX(substr(order_date, 1, 4) = '2019') AS y2019,
           MAX(substr(order_date, 1, 4) = '2020') AS y2020,
           MAX(substr(order_date, 1, 4) = '2021') AS y2021,
           MAX(substr(order_date, 1, 4) = '2022') AS y2022
    FROM orders
    WHERE substr(order_date, 6, 5) <= '10-31'
    GROUP BY customer_id
),
cohorts AS (
    SELECT c.customer_id,
           CAST(substr(c.first_order, 1, 4) AS INTEGER) AS cohort_year,
           f.y2018, f.y2019, f.y2020, f.y2021, f.y2022
    FROM customer_summary AS c
    JOIN flags AS f ON f.customer_id = c.customer_id
    WHERE substr(c.first_order, 6, 5) <= '10-31'
),
by_offset AS (
    SELECT cohort_year,
           CASE cohort_year + 1 WHEN 2019 THEN y2019 WHEN 2020 THEN y2020
                                WHEN 2021 THEN y2021 WHEN 2022 THEN y2022 END AS year_1,
           CASE cohort_year + 2 WHEN 2020 THEN y2020 WHEN 2021 THEN y2021
                                WHEN 2022 THEN y2022 END AS year_2,
           CASE cohort_year + 3 WHEN 2021 THEN y2021 WHEN 2022 THEN y2022 END AS year_3,
           CASE cohort_year + 4 WHEN 2022 THEN y2022 END AS year_4
    FROM cohorts
)
SELECT cohort_year,
       COUNT(*) AS customers,
       ROUND(100.0 * AVG(year_1), 1) AS pct_year_1,
       ROUND(100.0 * AVG(year_2), 1) AS pct_year_2,
       ROUND(100.0 * AVG(year_3), 1) AS pct_year_3,
       ROUND(100.0 * AVG(year_4), 1) AS pct_year_4
FROM by_offset
WHERE cohort_year <= 2021
GROUP BY cohort_year
ORDER BY cohort_year;
