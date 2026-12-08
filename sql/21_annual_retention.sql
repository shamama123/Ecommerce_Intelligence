-- Year-on-year retention: of customers active in a year, how many are active in the next?
-- Why: retention rate is a core KPI (Objective 4). Each year counts only January to
-- October, like-for-like with the 2022 observation window (D-010).
-- Reads the stored orders table (one customer on one date, D-011).
-- Objective: Objective 4 (retention rate).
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
)
SELECT 2018 AS year, SUM(y2018) AS active_customers, SUM(y2018 * y2019) AS retained,
       ROUND(100.0 * SUM(y2018 * y2019) / SUM(y2018), 1) AS pct_retained FROM flags
UNION ALL
SELECT 2019, SUM(y2019), SUM(y2019 * y2020), ROUND(100.0 * SUM(y2019 * y2020) / SUM(y2019), 1) FROM flags
UNION ALL
SELECT 2020, SUM(y2020), SUM(y2020 * y2021), ROUND(100.0 * SUM(y2020 * y2021) / SUM(y2020), 1) FROM flags
UNION ALL
SELECT 2021, SUM(y2021), SUM(y2021 * y2022), ROUND(100.0 * SUM(y2021 * y2022) / SUM(y2021), 1) FROM flags;
