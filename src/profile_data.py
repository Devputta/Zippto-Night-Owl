from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ORDERS = ROOT / "data" / "raw" / "orders.csv"

CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}

def main():
    df = pd.read_csv(ORDERS)
    city_norm = df["city"].astype(str).str.strip().str.lower().map(CITY_MAP)
    timestamp_utc = df["created_at"].astype(str).str.endswith("Z")
    dup_order_mask = df.duplicated("order_id", keep=False)
    summary = {
        "raw_rows": len(df),
        "exact_duplicate_rows_beyond_first": int(df.duplicated().sum()),
        "rows_with_repeated_order_id_beyond_first": int(df.duplicated("order_id").sum()),
        "distinct_order_ids_in_repeated_groups": int(df.loc[dup_order_mask, "order_id"].nunique()),
        "utc_timestamp_rows_Z_suffix": int(timestamp_utc.sum()),
        "test_rows": int(df["is_test"].sum()),
        "refund_rows": int(df["status"].eq("REFUNDED").sum()),
        "missing_delivered_minutes": int(df["delivered_minutes"].isna().sum()),
        "city_rows_needing_canonicalization": int((city_norm.notna() & df["city"].ne(city_norm)).sum()),
        "unknown_city_rows": int(city_norm.isna().sum()),
    }
    print("RAW DATA PROFILE")
    for k, v in summary.items():
        print(f"{k}: {v:,}")
    print("\nSTATUS COUNTS")
    print(df["status"].value_counts(dropna=False).to_string())
    print("\nCITY COUNTS")
    print(df["city"].value_counts(dropna=False).to_string())
    print("\nSOURCE SYSTEM COUNTS")
    print(df["source_system"].value_counts(dropna=False).to_string())
    print("\nNULL COUNTS")
    print(df.isna().sum().to_string())

if __name__ == "__main__":
    main()
