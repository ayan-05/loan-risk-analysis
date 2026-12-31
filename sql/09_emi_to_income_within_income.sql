-- Q9. Is a heavy EMI linked to default at every income level, or only for low earners?
-- EMI-to-income = this loan's monthly instalment / monthly income.
SELECT income_band,
       COUNT(*) AS loans,
       SUM(emi_to_income >= 0.10)                                               AS loans_heavy_emi,
       ROUND(100.0 * AVG(CASE WHEN emi_to_income <  0.05 THEN "default" END), 2) AS rate_emi_under_5pct,
       ROUND(100.0 * AVG(CASE WHEN emi_to_income >= 0.05
                               AND emi_to_income <  0.10 THEN "default" END), 2) AS rate_emi_5_to_10pct,
       ROUND(100.0 * AVG(CASE WHEN emi_to_income >= 0.10 THEN "default" END), 2) AS rate_emi_10pct_plus,
       CASE WHEN SUM(emi_to_income >= 0.10) < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM loans
GROUP BY income_band
ORDER BY income_band;
