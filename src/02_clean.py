"""Step 1b. Validate, clean, define the outcome, remove maturity bias, save analysis files."""
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from config import PROC, REPORTS, DATA_END, INCOME_BINS, DTI_BINS, EMI_BINS

log, decisions = [], []


def drop(df, bad, step, reason):
    """Remove the rows where bad is True and write one line in the row log."""
    out = df[~bad]
    log.append((step, reason, len(df), int(bad.sum()), len(out)))
    return out


# ---------- 1. LOAD, FIX NUMBER TYPES, REPORT DATA QUALITY ON THE RAW ROWS ----------
# Text columns are loaded as categories (each distinct text stored once), which saves a lot of RAM.
TEXT = ["term", "grade", "sub_grade", "emp_length", "home_ownership", "verification_status", "issue_d",
        "loan_status", "purpose", "addr_state", "last_pymnt_d", "application_type"]
file = pq.ParquetFile(PROC / "raw_selected.parquet", read_dictionary=TEXT)
data, qrows = {}, {}
for c in file.schema_arrow.names:                       # one column at a time keeps memory low
    col = file.read(columns=[c]).column(0).combine_chunks()
    qrows[c] = {"missing": col.null_count, "missing_pct": round(col.null_count / len(col) * 100, 3),
                "unique_values": len(col.unique().drop_null())}
    if c in TEXT or c == "id":
        data[c] = col.to_pandas()
        continue
    try:
        data[c] = pc.cast(pc.utf8_trim_whitespace(col), pa.float64()).to_pandas()
        bad = 0
    except pa.ArrowInvalid:                             # at least one value is not a number
        data[c] = pd.to_numeric(col.to_pandas(), errors="coerce")
        bad = int(data[c].isna().sum()) - col.null_count
    s = data[c]
    qrows[c].update(text_that_was_not_a_number=bad, **dict(zip(
        ["min", "p1", "median", "p99", "max"], s.quantile([0, .01, .5, .99, 1]))))
quality = pd.DataFrame(qrows).T
df = pd.DataFrame(data)
del data, col

impossible = {
    "annual_inc <= 0": (df.annual_inc <= 0).sum(), "dti < 0": (df.dti < 0).sum(),
    "dti = 999 (placeholder)": (df.dti == 999).sum(), "dti > 100": (df.dti > 100).sum(),
    "revol_util > 100": (df.revol_util > 100).sum(), "int_rate <= 0": (df.int_rate <= 0).sum(),
    "loan_amnt <= 0": (df.loan_amnt <= 0).sum(),
    "fico high < low": (df.fico_range_high < df.fico_range_low).sum(),
}
df = drop(df, df["loan_status"].isna(), "Footer rows", "Summary/blank lines in the CSV, not loans")
df["id"] = df["id"].astype("int64")
df = drop(df, df["id"].duplicated(), "Duplicate id", "Same loan listed twice")

# ---------- 2. FIX TEXT FIELDS ----------
def fix_text(s, func):
    """Apply func to the few distinct texts, then map it to all rows (much faster than row by row)."""
    return s.astype(object).map({v: func(v) for v in s.cat.categories})


df["term"] = fix_text(df["term"], lambda v: int(v.split()[0])).astype("int16")          # " 36 months" -> 36
df["emp_years"] = fix_text(df["emp_length"], lambda v: 0 if v.startswith("<")            # "< 1 year" -> 0
                           else int(v.split()[0].rstrip("+"))).astype("float32")         # "10+ years" -> 10
for c in ("issue_d", "last_pymnt_d"):
    df[c] = pd.to_datetime(fix_text(df[c], lambda v: pd.to_datetime(v, format="%b-%Y")))  # "Dec-2015" -> date
df["home_ownership"] = fix_text(df["home_ownership"], lambda v: "OTHER" if v in ("ANY", "NONE") else v)
impossible["last payment before issue"] = (df.last_pymnt_d < df.issue_d).sum()
decisions += [
    ("term", "Text ' 36 months' changed to the number 36"),
    ("emp_length", "'< 1 year' = 0 and '10+ years' = 10; missing stays missing (it may mean no job)"),
    ("issue_d, last_pymnt_d", "Text 'Dec-2015' changed to dates (first day of the month)"),
    ("loan_amnt vs funded_amnt", f"{(df.funded_amnt < df.loan_amnt - 1).sum():,} loans received less than requested; "
     "all money figures use funded_amnt"),
    ("home_ownership", "Rare values ANY and NONE joined into OTHER"),
]
assert df["last_pymnt_d"].max() == DATA_END, "Data end date changed: update config.DATA_END"

# ---------- 3. OUTCOME ----------
df["loan_status"] = df["loan_status"].astype(object)
status = df["loan_status"]
policy = status.str.startswith("Does not meet the credit policy")
policy_rate = status[policy].str.endswith("Charged Off").mean()
df = drop(df, policy, "Credit-policy exceptions",
          "Loans that LendingClub's own later policy would refuse; a different population")

status = df["loan_status"]
df["default"] = np.select([status.eq("Fully Paid"), status.isin(["Charged Off", "Default"])], [0, 1], -1)

# ---------- 4. MATURITY ----------
# issue month + term = month of the last scheduled EMI. It must fall BEFORE the data ends.
ym = df["issue_d"].dt.year * 12 + df["issue_d"].dt.month + df["term"]
mature = ym < DATA_END.year * 12 + DATA_END.month
df["issue_year"] = df["issue_d"].dt.year

# Evidence for the maturity rule: the rate you get if you skip it.
known = df["default"] >= 0
bias = pd.concat({
    "naive_loans": df[known].groupby(["term", "issue_year"]).size(),
    "naive_default_rate": df[known].groupby(["term", "issue_year"])["default"].mean(),
    "mature_loans": df[known & mature].groupby(["term", "issue_year"]).size(),
    "mature_default_rate": df[known & mature].groupby(["term", "issue_year"])["default"].mean(),
    "share_already_finished": known.groupby([df["term"], df["issue_year"]]).mean(),
}, axis=1).reset_index()
naive_rate, naive_n = df.loc[known, "default"].mean(), int(known.sum())

df = drop(df, ~mature, "Loan not mature", "Full term had not ended before Mar-2019 (avoids maturity bias)")
unresolved = df["default"].eq(-1)
unresolved_mix = df.loc[unresolved, "loan_status"].value_counts().to_dict()
df = drop(df, unresolved, "Result unknown", "Current, Late or In Grace Period even after full term")
hi_rate = (df["default"].sum() + unresolved.sum()) / (len(df) + unresolved.sum())

# ---------- 5. IMPOSSIBLE VALUES ----------
joint = df["application_type"].eq("Joint App")
df.loc[joint, "annual_inc"] = df.loc[joint, "annual_inc_joint"].fillna(df.loc[joint, "annual_inc"])
df.loc[joint, "dti"] = df.loc[joint, "dti_joint"].fillna(df.loc[joint, "dti"])
decisions.append(("Joint applications", f"{joint.sum():,} mature joint loans use the joint income and joint DTI"))
df = drop(df, ~(df["annual_inc"] > 0), "No income", "EMI-to-income cannot be calculated")
bad_dti = (df["dti"] < 0) | (df["dti"] > 100)
df["dti"] = df["dti"].mask(bad_dti)
decisions.append(("dti", f"{bad_dti.sum():,} values below 0 or above 100 set to missing, loan kept"))
decisions.append(("annual_inc outliers", "Very high incomes are kept (they can be real); medians and bands are used "
                  "so they do not distort results, and the model uses log income"))
decisions.append(("revol_util > 100", "Kept: a card can be over its limit"))

# ---------- 6. CROSS-CHECKS ON MONEY COLUMNS ----------
r = df["int_rate"] / 1200
emi = df["funded_amnt"] * r * (1 + r) ** df["term"] / ((1 + r) ** df["term"] - 1)
emi_ok = ((emi - df["installment"]).abs() <= 1).mean()
parts = df[["total_rec_prncp", "total_rec_int", "total_rec_late_fee", "recoveries"]].sum(axis=1)
sum_ok = ((parts - df["total_pymnt"]).abs() <= 1).mean()

# ---------- 7. NEW COLUMNS ----------
df["fico"] = (df["fico_range_low"] + df["fico_range_high"]) / 2
df["emi_to_income"] = df["installment"] / (df["annual_inc"] / 12)
df["net_received"] = df["total_pymnt"] - df["collection_recovery_fee"]
df["net_gain"] = df["net_received"] - df["funded_amnt"]
# Principal that never came back, after subtracting money recovered later (net of collection fees)
df["principal_lost"] = np.where(df["default"].eq(1), df["funded_amnt"] - df["total_rec_prncp"]
                                - (df["recoveries"] - df["collection_recovery_fee"]), 0.0)


def band(s, spec):
    return pd.cut(s, spec[0], labels=spec[1], right=False).astype(object).fillna("Unknown")


df["income_band"], df["dti_band"] = band(df["annual_inc"], INCOME_BINS), band(df["dti"], DTI_BINS)
df["emi_band"] = band(df["emi_to_income"], EMI_BINS)

df = df.drop(columns=["emp_length", "annual_inc_joint", "dti_joint", "fico_range_low", "fico_range_high"])
for c in df.select_dtypes(["object", "category"]):              # store as categories in A-Z order
    df[c] = df[c].astype(object).astype("category")
df = df.sort_values(["issue_d", "id"]).reset_index(drop=True)
df.to_parquet(PROC / "loans_clean.parquet", index=False)

# Every dollar must be explained: income - principal lost = net gain
income = df["total_rec_int"] + df["total_rec_late_fee"]
gap = income.sum() - df["principal_lost"].sum() - df["net_gain"].sum()
assert abs(gap) / df["funded_amnt"].sum() < 1e-4, f"Money does not reconcile: {gap:,.0f}"

# ---------- 8. SMALL SUMMARY FOR POWER BI AND EXCEL ----------
top = df["purpose"].value_counts().index[:6]
summary = (df.assign(purpose_group=df["purpose"].astype(object).where(df["purpose"].isin(top), "all other"))
           .groupby(["issue_year", "term", "grade", "purpose_group", "income_band", "emi_band"],
                    as_index=False, observed=True)
           .agg(loans=("id", "size"), defaults=("default", "sum"), amount_lent=("funded_amnt", "sum"),
                net_received=("net_received", "sum"), interest=("total_rec_int", "sum"),
                principal_lost=("principal_lost", "sum"), sum_int_rate=("int_rate", "sum")))
summary.round(2).to_csv(PROC / "portfolio_summary.csv", index=False)

# ---------- 9. REPORTS ----------
rowlog = pd.DataFrame(log, columns=["step", "reason", "rows_before", "rows_removed", "rows_after"])
rowlog.to_csv(REPORTS / "cleaning_row_log.csv", index=False)
pd.DataFrame(decisions, columns=["field", "decision"]).to_csv(REPORTS / "cleaning_decisions.csv", index=False)
quality.to_csv(REPORTS / "data_quality_raw.csv")
bias.to_csv(REPORTS / "maturity_bias.csv", index=False)
checks = {
    **{f"raw rows with {k}": int(v) for k, v in impossible.items()},
    "policy-exception default rate (excluded)": round(policy_rate, 4),
    "default rate WITHOUT maturity rule": round(naive_rate, 4), "loans WITHOUT maturity rule": naive_n,
    "default rate WITH maturity rule": round(df["default"].mean(), 4), "loans in final data": len(df),
    "default rate if every unresolved mature loan defaulted": round(hi_rate, 4),
    "share of loans where EMI formula matches installment within $1": round(emi_ok, 4),
    "share where principal+interest+fees+recoveries = total_pymnt within $1": round(sum_ok, 4),
    "unexplained dollars in income - loss = net gain": round(gap, 0),
    "missing dti in final data": int(df.dti.isna().sum()), "summary rows for Power BI": len(summary),
}
pd.Series(checks, name="value").rename_axis("check").to_csv(REPORTS / "validation_checks.csv")
print(rowlog.to_string()); print(pd.DataFrame(decisions).to_string()); print(unresolved_mix)
print(pd.Series(checks, dtype=object).to_string()); print(quality.to_string()); print(bias.round(4).to_string())
