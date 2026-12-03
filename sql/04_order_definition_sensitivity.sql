-- Order count under two definitions of an order.
SELECT
    (SELECT COUNT(*) FROM (
        SELECT DISTINCT customer_id, order_date
        FROM purchase_lines))                      AS orders_by_day,
    (SELECT COUNT(*) FROM (
        SELECT DISTINCT customer_id, order_date, shipping_state
        FROM purchase_lines))                      AS orders_by_day_and_state;