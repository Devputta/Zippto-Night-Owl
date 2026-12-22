-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100.0*avg((band='night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT band, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY band ORDER BY band;
-- Q5
SELECT band, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY band ORDER BY band;
-- Q6
WITH rider AS (SELECT hour::INT AS hr, rider_cost_per_order AS rider FROM read_csv('data/raw/cost_rider_by_hour.csv')),
cost AS (SELECT * FROM read_json_auto('data/raw/cost_sheet.json')),
o AS (
  SELECT band, cost.gross_margin_on_goods * (gmv - discount) + delivery_fee
         - rider - cost.packaging_cost_per_order AS margin
  FROM orders JOIN rider ON hr = hour(ts_ist) CROSS JOIN cost
  WHERE since_launch),
store_cost AS (
  SELECT (SELECT count(*) FROM read_csv('data/raw/stores.csv') WHERE night_enabled)
       * (SELECT count(DISTINCT ts_ist::DATE) FROM orders WHERE since_launch AND band='night')
       * (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS total)
SELECT band, round((sum(margin) - CASE WHEN band='night' THEN any_value(total) ELSE 0 END) / count(*), 2) AS margin_per_order
FROM o CROSS JOIN store_cost GROUP BY band ORDER BY band;

-- Q7
WITH rider AS (SELECT hour::INT AS hr, rider_cost_per_order AS rider FROM read_csv('data/raw/cost_rider_by_hour.csv')),
cost AS (SELECT * FROM read_json_auto('data/raw/cost_sheet.json')),
o AS (
  SELECT city, count(*) AS orders, sum(cost.gross_margin_on_goods * (gmv - discount) + delivery_fee
         - rider - cost.packaging_cost_per_order) AS margin
  FROM orders JOIN rider ON hr = hour(ts_ist) CROSS JOIN cost
  WHERE since_launch AND band='night' GROUP BY city),
store_cost AS (
  SELECT city, count(*)
       * (SELECT count(DISTINCT ts_ist::DATE) FROM orders WHERE since_launch AND band='night')
       * (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS total
  FROM read_csv('data/raw/stores.csv') WHERE night_enabled GROUP BY city)
SELECT city, round((margin - total) / orders, 2) AS night_margin_per_order
FROM o JOIN store_cost USING (city) ORDER BY night_margin_per_order;