-- How large is the exact-duplicate problem overall? (extra copies only, not the original rows)
WITH duplicated AS (
    SELECT
        customer_id, order_date, unit_price, quantity,
        shipping_state, title, product_code, category,
        COUNT(*) AS copies
    FROM purchase_lines
    GROUP BY customer_id, order_date, unit_price, quantity,
             shipping_state, title, product_code, category
    HAVING COUNT(*) > 1
),
per_customer AS (
    SELECT
        customer_id,
        SUM(copies - 1)                          AS extra_rows,
        SUM((copies - 1) * unit_price * quantity) AS extra_value
    FROM duplicated
    GROUP BY customer_id
),
totals AS (
    SELECT COUNT(*) AS lines, SUM(line_value) AS revenue
    FROM purchase_lines
)
SELECT
    COUNT(*)                                                      AS customers_with_duplicates,
    SUM(extra_rows)                                               AS extra_rows,
    ROUND(100.0 * SUM(extra_rows) / (SELECT lines FROM totals), 2)  AS pct_of_lines,
    ROUND(100.0 * SUM(extra_value) / (SELECT revenue FROM totals), 2) AS pct_of_revenue,
    SUM(extra_rows >= 100)                                        AS customers_with_100_plus_extra
FROM per_customer;