-- Q7. How much money was lent, came back, and was lost, by grade?
-- received       = principal + interest + late fees + recoveries - collection fees
-- principal_lost = principal of defaulted loans that never came back (after net recoveries)
SELECT grade,
       COUNT(*)                                             AS loans,
       ROUND(SUM(funded_amnt) / 1e6, 1)                       AS lent_million,
       ROUND(SUM(net_received) / 1e6, 1)                    AS received_million,
       ROUND(SUM(principal_lost) / 1e6, 1)                  AS principal_lost_million,
       ROUND(100.0 * SUM(principal_lost) / SUM(funded_amnt), 2) AS lost_pct_of_lent,
       ROUND(SUM(net_received) / SUM(funded_amnt), 4)         AS received_per_dollar_lent,
       CASE WHEN COUNT(*) < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM loans
GROUP BY grade
ORDER BY grade;
