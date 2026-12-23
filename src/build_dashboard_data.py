"""Creates the small file the public dashboard reads. Run after run.py."""
import duckdb

con = duckdb.connect("night_owl.duckdb", read_only=True)
con.execute("""
COPY (
WITH base AS (
  SELECT o.city, o.store_id AS store, hour(ts_ist) AS hr,
    date_trunc('week', ts_ist)::DATE AS week, since_launch, o.band,
    coalesce(e.experiment_group, 'unassigned') AS exp_group,
    dense_rank() OVER (ORDER BY o.customer_id) AS customer,
    gmv, (delivered_minutes <= promised_minutes)::INT AS on_time,
    0.22*(gmv-discount) + delivery_fee - r.rider_cost_per_order - 7 AS margin_before_store
  FROM orders o
  JOIN read_csv('data/raw/cost_rider_by_hour.csv') r ON r.hour = hour(ts_ist)
  LEFT JOIN read_csv('data/raw/experiment_assignment.csv') e ON e.customer_id = o.customer_id),
city_cost AS (  -- night store cost per city per week
  SELECT city, count(*)*7*2300 AS weekly_cost
  FROM read_csv('data/raw/stores.csv') WHERE night_enabled GROUP BY city)
SELECT base.*,
  margin_before_store - CASE WHEN band='night' AND since_launch
    THEN weekly_cost / count(*) OVER (PARTITION BY base.city, week, band) ELSE 0 END AS margin
FROM base JOIN city_cost USING (city)
) TO 'dashboard/orders.parquet' (FORMAT parquet, COMPRESSION zstd)
""")
print("saved dashboard/orders.parquet")
