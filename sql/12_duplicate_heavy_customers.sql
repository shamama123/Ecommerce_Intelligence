-- Which customers hold the most exact duplicate rows?
WITH duplicated AS (
    SELECT
        customer_id, order_date, unit_price, quantity,
        shipping_state, title, product_code, category,
        COUNT(*) AS copies
    FROM purchase_lines
    GROUP BY customer_id, order_date, unit_price, quantity,
             shipping_state, title, product_code, category
    HAVING COUNT(*) > 1
)
SELECT
    customer_id,
    COUNT(*)          AS duplicated_groups,
    SUM(copies - 1)   AS extra_rows,
    MAX(copies)       AS max_copies
FROM duplicated
GROUP BY customer_id
ORDER BY extra_rows DESC
LIMIT 5;