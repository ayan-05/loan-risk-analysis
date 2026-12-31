-- Q8. Does the higher interest charged to risky grades make up for the losses?
-- income_pct = interest and late fees earned per $100 lent; loss_pct = principal lost per $100 lent.
-- net_gain_pct is over the whole life of the loan. It is NOT a yearly return and it ignores
-- LendingClub's service fee, the cost of funds, and the time value of money.
WITH money AS (
    SELECT term, grade, COUNT(*) AS loans, SUM(funded_amnt) AS lent,
           SUM(total_rec_int + total_rec_late_fee) AS income,
           SUM(principal_lost) AS lost, SUM(net_gain) AS gain
    FROM loans GROUP BY term, grade
)
SELECT term, grade, loans,
       ROUND(100.0 * income / lent, 2) AS income_pct,
       ROUND(100.0 * lost   / lent, 2) AS loss_pct,
       ROUND(100.0 * gain   / lent, 2) AS net_gain_pct,
       ROUND(income / NULLIF(lost, 0), 2) AS income_per_dollar_lost,
       RANK() OVER (PARTITION BY term ORDER BY gain / lent DESC) AS rank_in_term,
       CASE WHEN loans < 1000 THEN 'SMALL GROUP' ELSE 'ok' END AS size_flag
FROM money
ORDER BY term, grade;
