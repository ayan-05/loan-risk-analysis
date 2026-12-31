-- Q5. DTI = monthly debt payments / monthly income. Do borrowers with more existing debt default more?
SELECT CASE WHEN dti IS NULL THEN 'Unknown'
            WHEN dti < 10 THEN '1. <10'
            WHEN dti < 15 THEN '2. 10-15'
            WHEN dti < 20 THEN '3. 15-20'
            WHEN dti < 25 THEN '4. 20-25'
            ELSE '5. 25+' END            AS dti_group,
       COUNT(*)                          AS loans,
       SUM("default")                    AS defaults,
       ROUND(100.0 * AVG("default"), 2)  AS default_rate_pct,
       CASE WHEN COUNT(*) < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM loans
GROUP BY dti_group
ORDER BY dti_group;
