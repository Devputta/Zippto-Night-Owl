import duckdb
import numpy as np
from scipy import stats

con = duckdb.connect("night_owl.duckdb", read_only=True)

# one row per assigned user (users with no orders count as zero)
u = con.execute("""
WITH x AS (
  SELECT customer_id,
    count(*) FILTER (WHERE NOT since_launch) AS pre_orders,
    count(*) FILTER (WHERE since_launch AND band='night') AS night_orders,
    avg(gmv) FILTER (WHERE since_launch AND band='night') AS night_aov,
    sum(0.22*(gmv-discount) + delivery_fee - r.rider_cost_per_order - 7)
      FILTER (WHERE since_launch AND band='night') AS night_margin
  FROM orders
  JOIN read_csv('data/raw/cost_rider_by_hour.csv') r ON r.hour = hour(ts_ist)
  GROUP BY customer_id)
SELECT experiment_group AS grp, coalesce(pre_orders,0) AS pre_orders,
  coalesce(night_orders,0) AS night_orders, night_aov,
  coalesce(night_margin,0) AS night_margin,
  (coalesce(night_orders,0) > 0)::INT AS converted
FROM read_csv('data/raw/experiment_assignment.csv') LEFT JOIN x USING (customer_id)
""").df()
f, c = u[u.grp == "free_delivery"], u[u.grp == "control"]

print("BALANCE CHECK")
print(f"  users: free {len(f):,}, control {len(c):,}, 50/50 test p = {stats.chisquare([len(f), len(c)]).pvalue:.3f}")
print(f"  pre-launch orders per user: free {f.pre_orders.mean():.3f}, control {c.pre_orders.mean():.3f}, "
      f"p = {stats.ttest_ind(f.pre_orders, c.pre_orders, equal_var=False).pvalue:.3f}")

print("\nEFFECTS (free minus control, 95% CI)")
for label, col in [("conversion", "converted"), ("night orders per user", "night_orders"),
                   ("night margin per user, before store cost", "night_margin")]:
    a, b = f[col].dropna(), c[col].dropna()
    diff = a.mean() - b.mean()
    half = 1.96 * np.sqrt(a.var()/len(a) + b.var()/len(b))
    p = stats.ttest_ind(a, b, equal_var=False).pvalue
    print(f"  {label}: {a.mean():.3f} vs {b.mean():.3f}, diff {diff:.3f} "
          f"[{diff-half:.3f}, {diff+half:.3f}], p = {p:.3g}")

# AOV is conditional on ordering, which the offer can influence: describe it, do not test it
print(f"  AOV per night buyer (descriptive only): {f.night_aov.mean():.2f} vs {c.night_aov.mean():.2f}")

print("\nWEEKLY LIFT IN NIGHT ORDERS PER USER")
w = con.execute("""
SELECT date_diff('day', DATE '2026-09-28', ts_ist::DATE)//7 + 1 AS week,
  count(*) FILTER (WHERE experiment_group='free_delivery') AS free,
  count(*) FILTER (WHERE experiment_group='control') AS control
FROM orders JOIN read_csv('data/raw/experiment_assignment.csv') USING (customer_id)
WHERE since_launch AND band='night' GROUP BY week ORDER BY week
""").df()
w["lift_pct"] = ((w.free/len(f)) / (w.control/len(c)) - 1) * 100
print(w.round(1).to_string(index=False))
print("\nBALANCE BY CITY AND SIGNUP MONTH (chi-square p-values)")
b = con.execute("""SELECT city, strftime(signup_date::DATE, '%Y-%m') AS month, experiment_group AS grp
FROM read_csv('data/raw/customers.csv') JOIN read_csv('data/raw/experiment_assignment.csv') USING (customer_id)""").df()
for col in ["city", "month"]:
    table = b.groupby([col, "grp"]).size().unstack(fill_value=0)
    print(f"  {col}: p = {stats.chi2_contingency(table).pvalue:.3f}")
