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
       * (SELECT date_diff('day', DATE '2026-09-28', max(ts_ist)::DATE) + 1 FROM orders WHERE since_launch)  -- all calendar nights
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
       * (SELECT date_diff('day', DATE '2026-09-28', max(ts_ist)::DATE) + 1 FROM orders WHERE since_launch)  -- all calendar nights
       * (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS total
  FROM read_csv('data/raw/stores.csv') WHERE night_enabled GROUP BY city)
SELECT city, round((margin - total) / orders, 2) AS night_margin_per_order
FROM o JOIN store_cost USING (city) ORDER BY night_margin_per_order;
-- Q8
WITH c AS (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND band='night' GROUP BY customer_id)
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM c;

-- Q9
SELECT band, round(100.0*sum(refund)/sum(gmv),2) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY band ORDER BY band;

-- Q10
SELECT (SELECT count(*) FROM typed) - (SELECT count(*) FROM dedup) AS duplicates_removed;

-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE ends_with(created_at,'Z');

-- Q12
WITH n AS (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND band='night' GROUP BY customer_id),
g AS (
  SELECT experiment_group, sum(coalesce(n,0))::DOUBLE / count(*) AS per_user
  FROM read_csv('data/raw/experiment_assignment.csv') LEFT JOIN n USING (customer_id)
  GROUP BY experiment_group)
SELECT round(f.per_user,3) AS free_delivery, round(c.per_user,3) AS control,
       round(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM g f, g c WHERE f.experiment_group='free_delivery' AND c.experiment_group='control';