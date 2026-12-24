-- Interview-style analysis queries. Run with:
--   docker compose exec db psql -U bpcis -d bpcis

-- 1. Month-over-month revenue growth (window function: LAG)
WITH monthly AS (
    SELECT date_trunc('month', sale_date)::date AS month, SUM(net_revenue) AS revenue
    FROM sales GROUP BY 1
)
SELECT month, revenue,
       ROUND(100 * (revenue / NULLIF(LAG(revenue) OVER (ORDER BY month), 0) - 1), 2) AS growth_pct
FROM monthly ORDER BY month;

-- 2. Top 3 products by gross profit in each branch (RANK with PARTITION BY)
WITH product_profit AS (
    SELECT branch_id, product_id, SUM(net_revenue - cogs) AS gross_profit
    FROM sales GROUP BY 1, 2
), ranked AS (
    SELECT *, RANK() OVER (PARTITION BY branch_id ORDER BY gross_profit DESC) AS position
    FROM product_profit
)
SELECT b.branch_name, p.product_name, r.gross_profit, r.position
FROM ranked r JOIN branches b USING (branch_id) JOIN products p USING (product_id)
WHERE r.position <= 3 ORDER BY b.branch_name, r.position;

-- 3. Branch net profit. Aggregate each side BEFORE joining, or rows multiply.
WITH s AS (SELECT branch_id, SUM(net_revenue - cogs) AS gross FROM sales GROUP BY 1),
     e AS (SELECT branch_id, SUM(amount) AS expenses FROM expenses GROUP BY 1)
SELECT b.branch_name, s.gross, COALESCE(e.expenses, 0) AS expenses,
       s.gross - COALESCE(e.expenses, 0) AS net_profit
FROM s JOIN branches b USING (branch_id) LEFT JOIN e USING (branch_id)
ORDER BY net_profit DESC;

-- 4. Unpaid invoices by age
SELECT CASE WHEN CURRENT_DATE - sale_date <= 30 THEN '0-30 days'
            WHEN CURRENT_DATE - sale_date <= 60 THEN '31-60 days'
            ELSE '60+ days' END AS age,
       COUNT(*) AS invoices, SUM(net_revenue) AS amount
FROM sales WHERE payment_status = 'Pending'
GROUP BY 1 ORDER BY 1;
