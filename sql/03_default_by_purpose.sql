-- Q3. Which loan purposes are linked to more defaults than the portfolio average?
-- CTE = a named temporary result. RANK() is a window function: it ranks rows without grouping them away.
WITH by_purpose AS (
    SELECT purpose, COUNT(*) AS loans, AVG("default") AS rate
    FROM loans GROUP BY purpose
), overall AS (
    SELECT AVG("default") AS rate FROM loans
)
SELECT RANK() OVER (ORDER BY p.rate DESC)         AS risk_rank,
       p.purpose, p.loans,
       ROUND(100.0 * p.rate, 2)                   AS default_rate_pct,
       ROUND(100.0 * (p.rate - o.rate), 2)        AS points_vs_average,
       CASE WHEN p.loans < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM by_purpose p CROSS JOIN overall o
ORDER BY risk_rank;
