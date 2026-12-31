# Findings and recommendations

All numbers come from the code in this repository. Recommendations are ideas to **test**, not proven fixes.

## 1. A heavy EMI is linked to more default
- **Evidence:** 19.5% default when this loan's EMI is 10% or more of monthly income (209,503 loans), against 11.7% when under 5% (211,353 loans). The gap is 7.9 points (95% CI 7.6 to 8.1). It holds at every income level, and inside every grade and term with enough loans (1.8 to 15.5 points).
- **For the lender:** the grade does not capture all of the affordability risk. The extra gap is small in grade A (1.8 points on 36-month loans) and large in grade D (7.8 points).
- **Recommendation:** add an EMI-to-income check for grades C and below. Above a chosen level, offer a smaller loan first instead of refusing.
- **Downside:** fewer or smaller loans, and lower-income borrowers are affected most.
- **Limit:** the effect is small overall (Cramér's V 0.09), so the ratio cannot decide a loan alone. Offering a smaller loan has not been tested here.

## 2. On 36-month loans, higher interest does not fully pay for higher risk
- **Evidence:** per $100 lent, grade B earned $14.07 in interest and fees, lost $5.38 and gained $8.70. Grade F earned $27.09, lost $22.70 and gained only $4.39.
- **For the lender:** beyond grade B, extra interest is more than cancelled by extra losses. Grades E and F still made money, but less per dollar and with more uncertainty.
- **Recommendation:** review pricing or limit volume for 36-month grades E and F.
- **Downside:** raising rates also raises the EMI, which finding 1 links to more default. Cutting volume gives up a positive gain.
- **Limit:** gain ignores cost of funds and service fees. If those exceed about $4 per $100, grade F would lose money; this data cannot tell us.

## 3. 60-month loans hold more than their share of losses
- **Evidence:** 12.9% of lending but 24.8% of lost principal. Within 2010-2013, 60-month loans defaulted more in every grade A to E, by 3 to 9 points.
- **For the lender:** term is a risk signal of its own. But these loans also collected interest for longer and ended with a higher whole-life gain, so they were not simply bad loans.
- **Recommendation:** set separate limits and pricing for 60-month loans, and track their losses separately.
- **Downside:** a shorter term means a higher EMI. Moving a borrower from 60 to 36 months could make the loan less affordable.
- **Limit:** mature 60-month loans exist only for 2010 to Feb 2014. Gains across terms are not yearly returns and cannot be compared directly.

## Also worth noting
- **Timing:** half of 36-month defaulters made their last payment by month 16, and 35.5% by month 12. This supports contacting borrowers early, but does not prove that contact would help.
- **Model:** on 36-month loans, the High band gained $4.85 per $100 against $7.73 for Low. It was still positive, so refusing everyone in the High band would have lowered total gain in this data.
