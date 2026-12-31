# Excel EMI calculator, cell by cell

Open `excel/emi_calculator.xlsx`. Rebuild it once by hand on a blank sheet: 20 minutes, and then you can explain every cell.

**EMI** = the fixed monthly payment that clears a loan in *n* months. `P` = loan amount, `r` = monthly rate, `n` = months.

| Cell | Type | Formula | Meaning |
|---|---|---|---|
| B5 to B9 | input | 10000, 12%, 36, 4000, 500 | Loan, yearly rate, months, monthly income, existing EMIs |
| B12, B13 | assumption | 30%, 40% | My editable cut-offs. **Not an official rule** |
| B16 | formula | `=B6/12` | Monthly rate |
| B17 | formula | `=IF(B6=0,B5/B7,-PMT(B16,B7,B5))` | EMI by Excel's own function |
| B18 | formula | `=IF(B6=0,B5/B7,B5*B16*(1+B16)^B7/((1+B16)^B7-1))` | EMI by the formula P r (1+r)^n / ((1+r)^n - 1) |
| B19 | check | `=IF(ABS(B17-B18)<0.005,"Yes","CHECK")` | Both must agree |
| B20, B21 | formula | `=B17*B7`, `=B20-B5` | Total repaid, total interest |
| B22, B23 | formula | `=B17/B8`, `=(B17+B9)/B8` (with a guard for zero income) | This EMI / income, and all EMIs / income |
| B24 | formula | nested `IF` on B12 and B13 | Comfortable, Stretched or High burden |

With the example inputs: EMI 332.14, total interest 1,957.15, all EMIs / income 20.8%, flag "Comfortable".

**Schedule sheet:** interest = opening balance x monthly rate; principal = EMI - interest; closing = opening - principal. The next month opens at the last closing balance. Month 1 is 100.00 interest and 232.14 principal; month 36 is 3.29 interest and 328.85 principal.

**PivotTable by hand:** click inside `LoanSummary` > **Insert > PivotTable > New sheet**. Rows = `grade`; Values = sum of `loans`, `defaults`, `amount_lent`; Filters = `term`, `issue_year`. Then **PivotTable Analyze > Fields, Items & Sets > Calculated Field**: name `default_rate`, formula `=defaults/loans`. The grand total should show 732,629 loans and 14.9%.

**Common mistakes:** using the yearly rate in PMT; typing 12 instead of 12%; averaging default rates instead of using a calculated field.
