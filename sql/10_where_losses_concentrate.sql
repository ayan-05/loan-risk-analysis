-- Q10. Which few segments hold most of the lost money?
-- SUM() OVER (ORDER BY ...) is a running total: another window function.
WITH seg AS (
    SELECT grade || ' / ' || term || 'm' AS segment, COUNT(*) AS loans,
           SUM(funded_amnt) AS lent, SUM(principal_lost) AS lost
    FROM loans GROUP BY grade, term
)
SELECT segment, loans,
       ROUND(100.0 * lent / SUM(lent) OVER (), 2) AS share_of_lending_pct,
       ROUND(100.0 * lost / SUM(lost) OVER (), 2) AS share_of_losses_pct,
       ROUND(100.0 * SUM(lost) OVER (ORDER BY lost DESC) / SUM(lost) OVER (), 2) AS running_share_of_losses_pct,
       CASE WHEN loans < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM seg
ORDER BY lost DESC;
