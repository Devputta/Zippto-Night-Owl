import duckdb
from pathlib import Path

con = duckdb.connect("night_owl.duckdb")
con.execute(Path("sql/01_clean.sql").read_text())

one = lambda q: con.execute(q).fetchone()[0]
print("DATA QUALITY")
for label, q in [
    ("raw rows", "SELECT count(*) FROM raw"),
    ("UTC rows", "SELECT count(*) FROM raw WHERE ends_with(created_at,'Z')"),
    ("city spellings before", "SELECT count(DISTINCT city) FROM raw"),
    ("city spellings after", "SELECT count(DISTINCT city) FROM typed"),
    ("duplicates removed", "SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup)"),
    ("test rows removed", "SELECT count(*) FROM dedup WHERE is_test"),
    ("refund rows", "SELECT count(*) FROM clean WHERE status='REFUNDED'"),
    ("refunds matched", "SELECT count(*) FROM orders WHERE refund>0"),
    ("delivered orders", "SELECT count(*) FROM orders"),
]:
    print(f"  {label}: {one(q):,}")

for block in Path("sql/02_questions.sql").read_text().split(";"):
    if block.strip():
        print("\n" + block.strip().splitlines()[0])
        print(con.execute(block).df().to_string(index=False))
