-- Where does each customer's purchase history end? (reveals export-date censoring)
WITH last_purchase AS (
    SELECT customer_id, MAX(order_date) AS last_date
    FROM purchase_lines
    GROUP BY customer_id
)
SELECT
    substr(last_date, 1, 7) AS last_month,
    COUNT(*)                AS customers
FROM last_purchase
GROUP BY last_month
ORDER BY last_month;