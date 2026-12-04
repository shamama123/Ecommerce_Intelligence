-- How concentrated is revenue across categories? (UNKNOWN excluded, observation window D-010)
WITH by_category AS (
    SELECT category, SUM(line_value) AS revenue
    FROM purchase_lines
    WHERE order_date <= '2022-10-31'
      AND category <> 'UNKNOWN'
    GROUP BY category
),
ranked AS (
    SELECT
        category,
        revenue,
        ROW_NUMBER() OVER (ORDER BY revenue DESC) AS category_rank,
        SUM(revenue) OVER (
            ORDER BY revenue DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS running_revenue,
        SUM(revenue) OVER () AS total_revenue
    FROM by_category
)
SELECT
    COUNT(*)                                                    AS categories,
    MIN(CASE WHEN running_revenue >= 0.5 * total_revenue THEN category_rank END) AS categories_for_50pct,
    MIN(CASE WHEN running_revenue >= 0.8 * total_revenue THEN category_rank END) AS categories_for_80pct
FROM ranked;