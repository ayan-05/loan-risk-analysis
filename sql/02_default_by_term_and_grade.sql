-- Q2. Are 60-month loans riskier than 36-month loans, even inside the same grade and the same years?
-- Only issue years that contain both terms (2010-2013) are used, so we compare like with like.
SELECT grade,
       SUM(term = 36)                                                AS loans_36m,
       SUM(term = 60)                                                AS loans_60m,
       ROUND(100.0 * AVG(CASE WHEN term = 36 THEN "default" END), 2) AS default_rate_36m_pct,
       ROUND(100.0 * AVG(CASE WHEN term = 60 THEN "default" END), 2) AS default_rate_60m_pct,
       ROUND(100.0 * (AVG(CASE WHEN term = 60 THEN "default" END)
                    - AVG(CASE WHEN term = 36 THEN "default" END)), 2) AS gap_points,
       CASE WHEN MIN(SUM(term = 36), SUM(term = 60)) < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM loans
WHERE issue_year BETWEEN 2010 AND 2013
GROUP BY grade
ORDER BY grade;
