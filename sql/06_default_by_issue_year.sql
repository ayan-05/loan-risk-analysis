-- Q6. Is each year's group of loans getting better or worse?
-- Terms are kept apart: mixing them would show a false trend, because 60-month loans
-- appear only for 2010 to early 2014 in the mature data.
-- LAG() is a window function that fetches the previous year's value.
WITH yearly AS (
    SELECT term, issue_year, COUNT(*) AS loans, AVG("default") AS rate, SUM(funded_amnt) AS lent
    FROM loans GROUP BY term, issue_year
)
SELECT term, issue_year, loans,
       ROUND(lent / 1e6, 1)     AS lent_million,
       ROUND(100.0 * rate, 2)   AS default_rate_pct,
       ROUND(100.0 * (rate - LAG(rate) OVER (PARTITION BY term ORDER BY issue_year)), 2) AS change_points,
       CASE WHEN loans < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM yearly
ORDER BY term, issue_year;
