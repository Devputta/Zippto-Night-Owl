-- Contribution margin per order by hour band and city, since launch.
-- Run after sql/01_clean.sql. Night rows include the store cost (4 stores x calendar nights x 2300 per city).
WITH x AS (
  SELECT city,
    CASE WHEN hour(ts_ist)<4 THEN '00-04' WHEN hour(ts_ist)<10 THEN '04-10'
         WHEN hour(ts_ist)<16 THEN '10-16' WHEN hour(ts_ist)<20 THEN '16-20' ELSE '20-24' END AS hour_band,
    0.22*(gmv-discount) + delivery_fee - r.rider_cost_per_order - 7 AS margin
  FROM orders JOIN read_csv('data/raw/cost_rider_by_hour.csv') r ON r.hour = hour(ts_ist)
  WHERE since_launch)
SELECT hour_band, city, count(*) AS orders,
  round((sum(margin) - CASE WHEN hour_band='00-04' THEN 4*(SELECT date_diff('day', DATE '2026-09-28', max(ts_ist)::DATE) + 1 FROM orders)*2300 ELSE 0 END)/count(*), 2) AS margin_per_order
FROM x GROUP BY hour_band, city ORDER BY hour_band, city;
