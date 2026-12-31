"""Step 5a. Build the Excel EMI calculator with live formulas (the PivotTable is added by 07_pivot.ps1)."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from config import PROC, ROOT

MAX_MONTHS = 120
FONT = "Arial"
title, bold = Font(name=FONT, size=15, bold=True), Font(name=FONT, size=10, bold=True)
normal, note = Font(name=FONT, size=10), Font(name=FONT, size=9, italic=True, color="666666")
inp, white = Font(name=FONT, size=10, color="0000FF"), Font(name=FONT, size=10, bold=True, color="FFFFFF")
yellow, navy = PatternFill("solid", fgColor="FFFF99"), PatternFill("solid", fgColor="0E3D7E")
red, green = PatternFill("solid", bgColor="F8D0D0"), PatternFill("solid", bgColor="CFEFD5")
line = Border(bottom=Side(style="thin", color="D0D0D0"))

wb = Workbook()
ws = wb.active
ws.title = "Calculator"
ws.sheet_view.showGridLines = False
for col, w in zip("ABCD", (44, 18, 4, 74)):
    ws.column_dimensions[col].width = w


def put(row, label, value=None, fmt=None, is_input=False, why=""):
    ws.cell(row, 1, label).font = normal
    c = ws.cell(row, 2, value)
    c.font, c.number_format = (inp if is_input else normal), fmt or "General"
    if is_input:
        c.fill = yellow
    ws.cell(row, 4, why).font = note
    for k in (1, 2):
        ws.cell(row, k).border = line


def head(row, text):
    for k in (1, 2):
        ws.cell(row, k).fill = navy
    ws.cell(row, 1, text).font = white


ws["A1"] = "EMI and Affordability Calculator"
ws["A1"].font = title
ws["A2"] = "Change only the yellow cells. Everything else is a formula. The values shown are an example, not a real borrower."
ws["A2"].font = note
M = '#,##0.00;(#,##0.00);"-"'
head(4, "Inputs")
put(5, "Loan amount", 10000, M, True, "Any currency, as long as income uses the same one")
put(6, "Yearly interest rate", 0.12, "0.00%", True, "0 is allowed: EMI is then amount / months")
put(7, "Number of months", 36, "0", True, f"1 to {MAX_MONTHS}")
put(8, "Monthly income", 4000, M, True, "Income before tax, to match the loan data")
put(9, "Existing EMIs per month", 500, M, True, "Payments already being made on other loans")
head(11, "Assumptions (my choice, NOT an official rule)")
put(12, "Comfortable up to (total EMIs / income)", 0.30, "0%", True, "Edit to match the lender's own policy")
put(13, "Stretched up to (above this = high burden)", 0.40, "0%", True, "Must be larger than the cell above")
head(15, "Results")
put(16, "Monthly rate (r)", "=B6/12", "0.0000%", why="Yearly rate / 12")
put(17, "EMI using PMT", "=IF(B6=0,B5/B7,-PMT(B16,B7,B5))", M, why="PMT returns a negative number (money going out), so a minus sign flips it")
put(18, "EMI using the formula", "=IF(B6=0,B5/B7,B5*B16*(1+B16)^B7/((1+B16)^B7-1))", M, why="P x r x (1+r)^n / ((1+r)^n - 1)")
put(19, "Do both methods agree?", '=IF(ABS(B17-B18)<0.005,"Yes","CHECK")')
put(20, "Total repaid", "=B17*B7", M, why="EMI x months")
put(21, "Total interest", "=B20-B5", M, why="Total repaid - loan amount")
put(22, "This EMI / income", '=IF(B8>0,B17/B8,"Enter income")', "0.0%", why="Same ratio as emi_to_income in the Python and SQL work")
put(23, "All EMIs / income", '=IF(B8>0,(B17+B9)/B8,"Enter income")', "0.0%", why="Includes existing EMIs. This is the one used for the flag")
put(24, "Affordability flag", '=IF(ISNUMBER(B23),IF(B23<=B12,"Comfortable",IF(B23<=B13,"Stretched","High burden")),"Enter income")')
put(25, "Does the schedule end at zero?", f'=IF(ABS(SUM(Schedule!D5:D{MAX_MONTHS + 4})-B5)<0.01,"Yes","CHECK")', why="All principal parts must add up to the loan amount")
for r in (17, 23, 24):
    ws.cell(r, 1).font = ws.cell(r, 2).font = bold
for r in range(5, 26):
    ws.cell(r, 2).alignment = Alignment(horizontal="right")
ws.conditional_formatting.add("B24", FormulaRule(formula=['$B$24="High burden"'], fill=red))
ws.conditional_formatting.add("B24", FormulaRule(formula=['$B$24="Comfortable"'], fill=green))
for cell, kind, a, b, msg in [("B5", "decimal", 1, 1e9, "Enter an amount above 0"), ("B6", "decimal", 0, 1, "Enter a rate such as 12%"),
                              ("B7", "whole", 1, MAX_MONTHS, f"Whole number, 1 to {MAX_MONTHS}"), ("B8", "decimal", 0, 1e9, "Enter income"),
                              ("B9", "decimal", 0, 1e9, "Enter 0 or more"), ("B12:B13", "decimal", 0, 1, "Enter a % from 0 to 100")]:
    v = DataValidation(type=kind, operator="between", formula1=str(a), formula2=str(int(b)), showErrorMessage=True, error=msg)
    ws.add_data_validation(v)
    v.add(cell)

sc = wb.create_sheet("Schedule")
sc["A1"] = "Monthly repayment schedule"
sc["A1"].font = title
sc["A2"] = "Early EMIs are mostly interest; later EMIs are mostly principal. That is why an early default hurts the lender most."
sc["A2"].font = note
for k, h in enumerate(["Month", "Opening balance", "Interest part", "Principal part", "EMI", "Closing balance"], 1):
    c = sc.cell(4, k, h)
    c.font, c.fill, c.alignment = white, navy, Alignment(horizontal="center")
    sc.column_dimensions["ABCDEF"[k - 1]].width = 18
for i in range(1, MAX_MONTHS + 1):
    r = i + 4
    row = [f'=IF({i}<=Calculator!$B$7,{i},"")', "=Calculator!$B$5" if i == 1 else f'=IF(A{r}="","",F{r - 1})',
           f'=IF(A{r}="","",B{r}*Calculator!$B$16)', f'=IF(A{r}="","",E{r}-C{r})',
           f'=IF(A{r}="","",Calculator!$B$17)', f'=IF(A{r}="","",B{r}-D{r})']
    for k, f in enumerate(row, 1):
        c = sc.cell(r, k, f)
        c.font, c.number_format = normal, "0" if k == 1 else '#,##0.00;(#,##0.00);0.00'
sc.freeze_panes = "A5"

# Small table that feeds the PivotTable (one row per year, term, grade and EMI band)
s = pd.read_csv(PROC / "portfolio_summary.csv")
s = s.groupby(["issue_year", "term", "grade", "emi_band"], as_index=False)[
    ["loans", "defaults", "amount_lent", "net_received", "principal_lost"]].sum()
da = wb.create_sheet("LoanSummary")
da.append(list(s.columns))
for row in s.itertuples(index=False):
    da.append(list(row))
for c in da[1]:
    c.font, c.fill = white, navy
for k in range(1, len(s.columns) + 1):
    da.column_dimensions["ABCDEFGHI"[k - 1]].width = 16
da.freeze_panes = "A2"
wb.save(ROOT / "excel" / "emi_calculator.xlsx")
print(f"excel/emi_calculator.xlsx: calculator, {MAX_MONTHS}-month schedule, {len(s)} summary rows")
