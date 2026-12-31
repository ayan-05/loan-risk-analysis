"""Final check. The same number must appear in Python, SQL, Excel, the dashboard, the README and the resume notes."""
import json
import sys
import pandas as pd
from openpyxl import load_workbook
from config import PROC, REPORTS, ROOT, LEAKED

fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


df = pd.read_parquet(PROC / "loans_clean.parquet", columns=["id", "grade", "term", "emi_to_income", "int_rate", "funded_amnt",
                     "default", "principal_lost", "net_received", "net_gain", "total_rec_int", "total_rec_late_fee"])
n, bad, lent, lost = len(df), int(df["default"].sum()), df.funded_amnt.sum(), df.principal_lost.sum()
sql = {p.stem[:2]: pd.read_csv(p) for p in (REPORTS / "sql_results").glob("*.csv")}

# 1. SQL
g = df.groupby("grade", observed=True).agg(loans=("id", "size"), defaults=("default", "sum"), lent=("funded_amnt", "sum"), lost=("principal_lost", "sum"))
check("SQL loans and defaults by grade", (g.loans.values == sql["01"].loans.values).all() and (g.defaults.values == sql["01"].defaults.values).all())
check("SQL money by grade", ((g.lent / 1e6).round(1).values == sql["07"].lent_million.values).all() and ((g.lost / 1e6).round(1).values == sql["07"].principal_lost_million.values).all())
for q in ("03", "04", "05", "06", "08", "09", "10"):
    check(f"SQL query {q} covers every loan", sql[q].loans.sum() == n)

# 2. Summary file (feeds Power BI and the dashboard)
s = pd.read_csv(PROC / "portfolio_summary.csv")
check("Summary file totals", s.loans.sum() == n and s.defaults.sum() == bad and abs(s.amount_lent.sum() - lent) < 1 and abs(s.principal_lost.sum() - lost) < 200)

# 3. Excel PivotTable
wb = load_workbook(ROOT / "excel" / "emi_calculator.xlsx", data_only=True)
if "Pivot" in wb.sheetnames:
    tot = next(r for r in wb["Pivot"].iter_rows(values_only=True) if r[0] == "Grand Total")
    check("Excel PivotTable totals", tot[1] == n and tot[2] == bad and abs(tot[4] - lent) < 1)
    check("Excel EMI methods agree", wb["Calculator"]["B19"].value == "Yes" and wb["Calculator"]["B25"].value == "Yes")

# 4. Dashboard: start the real app without a browser and read its cards
from streamlit.testing.v1 import AppTest
at = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=60).run()
cards = {m.label: m.value for m in at.metric}
check("Dashboard cards", not at.exception and cards.get("Total loans") == f"{n:,}" and cards.get("Default rate") == f"{bad / n:.2%}"
      and cards.get("Principal lost") == f"${lost / 1e6:,.0f}M", str(cards))
at.sidebar.radio[0].set_value("Risk and repayment").run()
check("Dashboard page 2 opens", not at.exception)

# 5. No leaked columns in the model
setup = json.load(open(REPORTS / "model_setup.json"))
used = setup["features"] + setup["lender_view_features"]
check("No leaked columns in the model", not set(used) & set(LEAKED), f"{len(used)} inputs")

# 6. Every number written in the text files
heavy, light = df[df.emi_to_income >= .10]["default"].mean(), df[df.emi_to_income < .05]["default"].mean()
m = pd.read_csv(REPORTS / "model_metrics.csv").set_index("model")
b = pd.read_csv(REPORTS / "risk_bands_test.csv").actual_rate
t36 = df[df.term.eq(36)].groupby("grade", observed=True)[["net_gain", "funded_amnt"]].sum()
gain = t36.net_gain / t36.funded_amnt * 100
is60 = df.term.eq(60)
facts = {
    "loans analysed": f"{n:,}", "default rate": f"{bad / n:.2%}", "lent": f"${lent / 1e9:.2f} billion", "lost": f"${lost / 1e6:,.0f} million",
    "heavy EMI rate": f"{heavy:.1%}", "light EMI rate": f"{light:.1%}", "gain B": f"${gain['B']:.2f}", "gain F": f"${gain['F']:.2f}",
    "60m share of lending": f"{df[is60].funded_amnt.sum() / lent:.1%}", "60m share of losses": f"{df[is60].principal_lost.sum() / lost:.1%}",
    "AUC logistic": f"{m.auc['Logistic, application data']:.3f}", "AUC grade only": f"{m.auc['Baseline: grade only']:.3f}",
    "AUC best": f"{m.auc['Tree model, plus grade and rate']:.3f}", "Low band": f"{b[0]:.1%}", "High band": f"{b[2]:.1%}",
}
for file, keys in [("README.md", facts), ("my_notes/RESUME_AND_INTERVIEW.md", ["loans analysed", "heavy EMI rate", "light EMI rate", "gain B", "gain F", "AUC logistic", "Low band", "High band"])]:
    p = ROOT / file
    if p.exists():
        text = p.read_text(encoding="utf-8")
        missing = [f"{k} {facts[k]}" for k in keys if facts[k] not in text]
        check(f"Numbers in {file}", not missing, "missing: " + ", ".join(missing) if missing else f"{len(keys)} matched")
print("\nALL CHECKS PASSED" if not fails else f"\n{fails} CHECK(S) FAILED")
sys.exit(bool(fails))
