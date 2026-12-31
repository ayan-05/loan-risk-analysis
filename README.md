# Loan Default Risk and Repayment Analysis

**Which borrowers fail to repay, and what should the lender change?**

An end-to-end analysis of 2.26 million LendingClub loans: cleaning, SQL, repayment and affordability analysis, a credit-risk prototype, an Excel EMI calculator and an interactive dashboard.

![Portfolio overview](reports/figures/dashboard_1_overview.png)

## Key findings

Based on **732,629** finished loans worth **$9.67 billion**. **14.94%** defaulted and **$793 million** of principal was never recovered.

| # | Finding | Evidence |
|---|---|---|
| 1 | **A heavy EMI is linked to more default** | 19.5% default when the EMI takes 10% or more of income, against 11.7% when it takes under 5%. The gap appears inside every grade and term tested, but the overall effect is small (Cramér's V 0.09). |
| 2 | **On 36-month loans, higher interest does not fully pay for higher risk** | Net gain per $100 lent peaks at $8.70 in grade B and falls to $4.39 in grade F. |
| 3 | **60-month loans hold more than their share of losses** | 12.9% of lending but 24.8% of lost principal. Inside grades A to E they default 3 to 9 points more often than 36-month loans. |

![Net gain by grade](reports/figures/06_net_gain_by_grade.png)

**A trap worth knowing:** with both terms mixed together, grades F and G look like the *most* profitable. That is a mix effect (Simpson's paradox): risky grades contain more 60-month loans, which collect interest for longer.

Full findings with recommendations, downsides and limits: [docs/FINDINGS.md](docs/FINDINGS.md)

## Risk model: an honest result

Trained on loans issued 2007-2013, tested on 2014 to Feb 2016, using only facts known at approval.

| Model | ROC-AUC on newer loans |
|---|---|
| Same risk for everyone | 0.500 |
| **My logistic model, application data only** | **0.643** |
| Tree-based model, application data only | 0.646 |
| LendingClub grade alone | 0.663 |
| Logistic model plus grade and interest rate | 0.673 |
| Tree-based model plus grade and interest rate | 0.678 |

- My model ranks risk better than chance, but **LendingClub's own grade is better on its own**. Adding my inputs to the grade improves it only slightly.
- It still sorts unseen loans into useful bands: **9.0%** actual default in Low, 17.6% in Medium, **26.7%** in High.
- Accuracy misleads here. Approving everyone is 85.3% "accurate" and catches no defaults.
- Fairness concern: among borrowers who *did* repay, 28.1% of those earning under $40k were marked High risk, against 0.8% of those earning $120k or more. This is a learning prototype and must not be used for real decisions.

![Risk bands and calibration](reports/figures/08_risk_bands.png)

## Method

1. **Clean** (`src/01_extract.py`, `src/02_clean.py`): 31 of 151 columns, read in blocks so it runs on an 8 GB laptop. Every removed row is logged in [reports/cleaning_row_log.csv](reports/cleaning_row_log.csv).
2. **Avoid maturity bias**: only loans whose full term ended before March 2019 are kept. Skipping this rule gives a default rate of 19.96% instead of 14.94%.
3. **SQL** ([sql/](sql)): 10 business questions in SQLite using CTEs, CASE and window functions. Loan counts sit beside every rate and small groups are flagged.
4. **EDA** ([notebook](notebooks/05_eda_repayment.ipynb)): 8 charts, confidence intervals, a chi-square test and effect sizes.
5. **Model** (`src/04_model.py`): logistic regression and gradient-boosted trees, split by time, with no leaked columns.
6. **Excel** ([excel/emi_calculator.xlsx](excel/emi_calculator.xlsx)): EMI by two methods, repayment schedule, affordability flag, PivotTable.
7. **Dashboard** ([dashboard/app.py](dashboard/app.py)): two pages with filters, built in Streamlit.
8. **Reconcile** (`src/08_reconcile.py`): checks that Python, SQL, Excel, the dashboard and this README show the same numbers.

**Outcome:** Fully Paid = 0; Charged Off or Default = 1. Loans under "Does not meet the credit policy" (2,749) are left out because the lender would no longer approve them.

## Limitations

- US loans in dollars from 2007 to Feb 2016. Results may not hold for India, for today, or for other lenders.
- Only *approved* loans are included. Rejected applicants are unknown (selection bias).
- These are links, not proof of cause.
- Net gain covers the whole life of a loan. It is not a yearly return, and it ignores service fees, cost of funds and the time value of money. Do not compare 36- and 60-month gains directly.
- 824 loans (0.1%) were still unresolved after their full term and are excluded. If all had defaulted, the rate would be 15.04%.
- The test period has very few 60-month loans, so the model is mostly tested on 36-month loans.

## Run it

Needs Python 3.10 or newer. The PivotTable step also needs Windows and Excel; without them it is skipped.

```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Download `accepted_2007_to_2018Q4.csv.gz` from [Kaggle: wordsforthewise/lending-club](https://www.kaggle.com/datasets/wordsforthewise/lending-club) into `data/raw/`, then:

```bash
python run_all.py                    # everything, a few minutes
streamlit run dashboard/app.py       # dashboard; works without the raw data
```

![Risk and repayment](reports/figures/dashboard_2_risk.png)

**Data:** LendingClub accepted loans 2007 to 2018 Q4, via Kaggle, marked CC0 public domain. The raw file is not stored here.
