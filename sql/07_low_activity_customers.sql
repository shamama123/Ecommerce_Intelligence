-- Who are the low-order customers? Compare order-count groups.
SELECT
    CASE
        WHEN orders < 10  THEN '1: under 10 orders'
        WHEN orders < 50  THEN '2: 10 to 49'
        WHEN orders < 150 THEN '3: 50 to 149'
        WHEN orders < 300 THEN '4: 150 to 299'
        ELSE                   '5: 300 or more'
    END                                               AS order_group,
    COUNT(*)                                          AS customers,
    SUM(first_order >= '2019-01-01')                  AS joined_2019_or_later,
    SUM(last_order < '2022-01-01')                    AS last_order_before_2022,
    SUM(active_span_days >= 1500)                     AS span_1500_days_plus,
    ROUND(100.0 * SUM(revenue)
          / (SELECT SUM(revenue) FROM customer_summary), 1) AS revenue_share_pct
FROM customer_summary
GROUP BY order_group
ORDER BY order_group;