"""Shared paths and definitions. Every script imports from here, so a rule is written once."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
SQL_DIR = ROOT / "sql"
for p in (PROC, FIGS):
    p.mkdir(parents=True, exist_ok=True)

# Last month in which any payment appears in the file. 02_clean.py checks this against the data.
DATA_END = pd.Timestamp("2019-03-01")

COLUMNS = [
    "id", "loan_amnt", "term", "int_rate", "installment", "grade", "sub_grade", "emp_length",
    "home_ownership", "annual_inc", "verification_status", "issue_d", "loan_status", "purpose",
    "addr_state", "dti", "delinq_2yrs", "fico_range_low", "fico_range_high", "revol_util",
    "total_pymnt", "total_rec_prncp", "total_rec_int", "recoveries", "last_pymnt_d",
    # extras: funded_amnt is the money really lent (loan_amnt is only the amount requested);
    # the others are needed to check the money columns and to handle joint applications
    "funded_amnt", "total_rec_late_fee", "collection_recovery_fee", "application_type", "annual_inc_joint", "dti_joint",
]

# Known only AFTER the loan was approved. Must never be a model input.
LEAKED = ["total_pymnt", "total_rec_prncp", "total_rec_int", "recoveries", "last_pymnt_d",
          "total_rec_late_fee", "collection_recovery_fee", "loan_status", "net_gain", "principal_lost"]

# Bands: [low, high). Labels start with a number so they sort correctly in every tool.
INCOME_BINS = ([0, 40_000, 60_000, 80_000, 120_000, float("inf")],
               ["1. <40k", "2. 40-60k", "3. 60-80k", "4. 80-120k", "5. 120k+"])
DTI_BINS = ([0, 10, 15, 20, 25, float("inf")],
            ["1. <10", "2. 10-15", "3. 15-20", "4. 20-25", "5. 25+"])
EMI_BINS = ([0, .04, .06, .08, .10, .15, float("inf")],
            ["1. <4%", "2. 4-6%", "3. 6-8%", "4. 8-10%", "5. 10-15%", "6. 15%+"])
