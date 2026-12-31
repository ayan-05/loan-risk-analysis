"""Step 2. Load the clean loans into SQLite, run every file in sql/, save each answer as CSV."""
import sqlite3
import pandas as pd
from config import PROC, REPORTS, SQL_DIR

cols = ["id", "issue_year", "loan_amnt", "funded_amnt", "term", "int_rate", "installment", "grade", "sub_grade", "purpose",
        "home_ownership", "annual_inc", "dti", "fico", "emi_to_income", "income_band", "dti_band", "emi_band",
        "total_rec_int", "total_rec_late_fee", "net_received", "net_gain", "principal_lost", "default"]
df = pd.read_parquet(PROC / "loans_clean.parquet", columns=cols)
for c in df.select_dtypes("category"):
    df[c] = df[c].astype(object)

db = PROC / "loans.db"
db.unlink(missing_ok=True)                 # always rebuild from the clean file
con = sqlite3.connect(db)
df.to_sql("loans", con, index=False, chunksize=50_000)
out = REPORTS / "sql_results"
out.mkdir(exist_ok=True)
for f in sorted(SQL_DIR.glob("*.sql")):
    res = pd.read_sql(f.read_text(encoding="utf-8"), con)
    res.to_csv(out / f"{f.stem}.csv", index=False)
    print(f"\n=== {f.stem}\n{res.to_string(index=False)}")
con.close()
