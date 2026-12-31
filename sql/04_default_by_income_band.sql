-- Q4. How does the default rate change with yearly income?
SELECT CASE WHEN annual_inc <  40000 THEN '1. <40k'
            WHEN annual_inc <  60000 THEN '2. 40-60k'
            WHEN annual_inc <  80000 THEN '3. 60-80k'
            WHEN annual_inc < 120000 THEN '4. 80-120k'
            ELSE '5. 120k+' END          AS income_group,
       COUNT(*)                          AS loans,
       SUM("default")                    AS defaults,
       ROUND(100.0 * AVG("default"), 2)  AS default_rate_pct,
       ROUND(AVG(loan_amnt), 0)          AS avg_loan,
       CASE WHEN COUNT(*) < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM loans
GROUP BY income_group
ORDER BY income_group;
