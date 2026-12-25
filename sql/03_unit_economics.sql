-- Contribution margin per order by hour band and city, since launch.
-- Run after sql/01_clean.sql. Store counts come from stores.csv and costs from cost_sheet.json.
WITH cost AS (SELECT * FROM read_json_auto('data/raw/cost_sheet.json')),
nights AS (  -- calendar nights since launch
  SELECT date_diff('day', DATE '2026-09-28', max(ts_ist)::DATE) + 1 AS n FROM orders WHERE since_launch),
store_cost AS (
  SELECT city, count(*) * any_value(nights.n) * any_value(cost.night_store_cost_per_store_per_night_inr) AS total
  FROM read_csv('data/raw/stores.csv') CROSS JOIN nights CROSS JOIN cost
  WHERE night_enabled GROUP BY city),
x AS (
  SELECT city,
    CASE WHEN hour(ts_ist)<4 THEN '00-04' WHEN hour(ts_ist)<10 THEN '04-10'
         WHEN hour(ts_ist)<16 THEN '10-16' WHEN hour(ts_ist)<20 THEN '16-20' ELSE '20-24' END AS hour_band,
    cost.gross_margin_on_goods * (gmv-discount) + delivery_fee
      - r.rider_cost_per_order - cost.packaging_cost_per_order AS margin
  FROM orders JOIN read_csv('data/raw/cost_rider_by_hour.csv') r ON r.hour = hour(ts_ist) CROSS JOIN cost
  WHERE since_launch)
SELECT hour_band, city, count(*) AS orders,
  round((sum(margin) - CASE WHEN hour_band='00-04' THEN any_value(total) ELSE 0 END) / count(*), 2) AS margin_per_order
FROM x JOIN store_cost USING (city) GROUP BY hour_band, city ORDER BY hour_band, city;
