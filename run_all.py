"""Run the whole project in order:  python run_all.py
Needs data/raw/accepted_2007_to_2018Q4.csv.gz (see README)."""
import platform
import subprocess
import sys
import time

py = sys.executable
steps = [
    ("Extract columns", [py, "src/01_extract.py"]),
    ("Clean and validate", [py, "src/02_clean.py"]),
    ("SQL analysis", [py, "src/03_sql.py"]),
    ("Risk model", [py, "src/04_model.py"]),
    ("EDA notebook", [py, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace", "notebooks/05_eda_repayment.ipynb"]),
    ("Excel calculator", [py, "src/06_excel.py"]),
]
if platform.system() == "Windows":
    steps.append(("Excel PivotTable", ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "src/07_pivot.ps1"]))
steps.append(("Check that numbers match", [py, "src/08_reconcile.py"]))

for name, cmd in steps:
    start = time.time()
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"{'OK  ' if res.returncode == 0 else 'FAIL'} {name:<26}{time.time() - start:6.0f}s", flush=True)
    if res.returncode:
        if name == "Excel PivotTable":
            print("     Skipped: Excel is not available. Build it by hand with docs/EXCEL_GUIDE.md.")
            continue
        sys.exit(res.stdout[-1500:] + res.stderr[-3000:])
print(res.stdout)
