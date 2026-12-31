-- Q1. Does LendingClub's own grade (A = safest, G = riskiest) separate good and bad loans?
-- AVG of a 0/1 column is the share of 1s, which is the default rate.
SELECT grade,
       COUNT(*)                          AS loans,
       SUM("default")                    AS defaults,
       ROUND(100.0 * AVG("default"), 2)  AS default_rate_pct,
       ROUND(AVG(int_rate), 2)           AS avg_int_rate_pct,
       CASE WHEN COUNT(*) < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM loans
GROUP BY grade
ORDER BY grade;
