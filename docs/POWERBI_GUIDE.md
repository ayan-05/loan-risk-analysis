# Build the Power BI dashboard (about 60 to 90 minutes)

Power BI Desktop is free from the Microsoft Store and needs Windows. No raw data is needed: only two small files.

## 1. Load the data
1. **Home > Get data > Text/CSV** > `data/processed/portfolio_summary.csv` > **Load**.
2. Repeat for `reports/risk_bands_test.csv`.
3. Open **Model view**. If Power BI drew a line between the tables, delete it. The bands describe only the test loans, so slicers must not change them.
4. In **Table view**, click `issue_year`, then **Column tools > Summarization > Don't summarize**. Do the same for `term`.

Each row of `portfolio_summary` is a *group* of loans (same year, term, grade, purpose, income band, EMI band). So always **sum first, then divide**. Never average rows.

## 2. Create the measures
Right-click `portfolio_summary` > **New measure**, once for each:

```DAX
Total Loans = SUM ( portfolio_summary[loans] )
Defaults = SUM ( portfolio_summary[defaults] )
Amount Lent = SUM ( portfolio_summary[amount_lent] )
Net Received = SUM ( portfolio_summary[net_received] )
Principal Lost = SUM ( portfolio_summary[principal_lost] )
Default Rate = DIVIDE ( [Defaults], [Total Loans] )
Avg Interest Rate = DIVIDE ( SUM ( portfolio_summary[sum_int_rate] ), [Total Loans] )
Interest and Fees = [Net Received] - [Amount Lent] + [Principal Lost]
Lost per 100 = DIVIDE ( [Principal Lost], [Amount Lent] ) * 100
Earned per 100 = DIVIDE ( [Interest and Fees], [Amount Lent] ) * 100
Net Gain per 100 = [Earned per 100] - [Lost per 100]
Default Rate (1000+ loans) = IF ( [Total Loans] >= 1000, [Default Rate] )
```

| Measure | Why it is written this way |
|---|---|
| `Default Rate` | `DIVIDE` returns blank instead of an error when a filter leaves no loans |
| `Avg Interest Rate` | The file stores the *sum* of rates in each group, so dividing by loans gives the true average |
| `Interest and Fees` | Money received minus money lent is the net gain; adding back lost principal leaves what was earned |
| `Default Rate (1000+ loans)` | Hides small, unreliable groups |

Format `Default Rate` as a percentage with 2 decimals. `Avg Interest Rate` is already in percent, so use a plain decimal number.

## 3. Page 1: Portfolio Overview
1. Double-click the page tab and rename it.
2. **Card** visuals: Total Loans, Amount Lent, Default Rate, Avg Interest Rate, Principal Lost.
3. **Line chart**: X = `issue_year`, Y = `Default Rate (1000+ loans)`, Legend = `term`. Keep the term legend: without it, 2010 to 2014 rises just because 60-month loans appear.
4. **Clustered column chart**: X = `grade`, Y = `Default Rate`. Sort by grade, ascending (visual **... > Sort axis**).
5. **Slicers**: `issue_year`, `term`, `grade`.

## 4. Page 2: Risk and Repayment
1. Column charts of `Default Rate` by `emi_band` and by `income_band` (sort by the band name, ascending).
2. Bar chart of `Default Rate` by `purpose_group`.
3. Clustered column: X = `grade`, Y = `Earned per 100` and `Lost per 100`. Add a `term` slicer and select 36.
4. From `risk_bands_test`: column chart, X = `risk_band`, Y = `actual_rate` (Average). Add a text box: "Unseen loans, 2014 to Feb 2016. Not affected by slicers."
5. **View > Sync slicers** to use the same slicers on both pages.

## 5. Check against SQL
With no slicers selected you must see:

| Card | Expected | Checked in |
|---|---|---|
| Total Loans | 732,629 | `sql_results/01` (sum) |
| Defaults | 109,461 | `sql_results/01` (sum) |
| Default Rate | 14.94% | 109,461 / 732,629 |
| Amount Lent | $9.67 billion | `sql_results/07` (sum) |
| Principal Lost | $793 million | `sql_results/07` (sum) |
| Default Rate, grade A / G | 5.50% / 38.21% | `sql_results/01` |
| Net Gain per 100, term 36, grade B / F | 8.70 / 4.39 | `sql_results/08` |

If a number is off: look for an accidental filter, a relationship between the tables, or a rate that is averaged instead of divided.

Save as `dashboard/loan_risk.pbix`, take screenshots and add them to the README.
