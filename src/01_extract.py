"""Step 1a. Read the big compressed CSV once, in small blocks, and keep only the needed columns."""
import pyarrow as pa
import pyarrow.csv as pv
import pyarrow.parquet as pq
from config import RAW, PROC, COLUMNS

files = sorted(RAW.glob("**/accepted_2007_to_2018*.csv*"))
if not files:
    raise SystemExit("Put accepted_2007_to_2018Q4.csv(.gz) in data/raw first (see README).")
src = files[0]

# Everything is read as text. Types are fixed later, in 02_clean.py, where problems can be counted.
reader = pv.open_csv(
    src,
    read_options=pv.ReadOptions(block_size=16 << 20),            # about 16 MB at a time
    parse_options=pv.ParseOptions(newlines_in_values=True),      # some text fields contain line breaks
    convert_options=pv.ConvertOptions(include_columns=COLUMNS, strings_can_be_null=True,
                                      column_types={c: pa.string() for c in COLUMNS}),
)
rows = 0
with pq.ParquetWriter(PROC / "raw_selected.parquet", reader.schema) as out:
    for block in reader:
        rows += block.num_rows
        out.write_batch(block)
print(f"{src.name}: {rows:,} rows, {len(COLUMNS)} columns kept -> data/processed/raw_selected.parquet")
