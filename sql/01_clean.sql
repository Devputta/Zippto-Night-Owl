-- Step 1: load everything as text so nothing is silently converted
CREATE OR REPLACE TABLE raw AS
SELECT * FROM read_csv('data/raw/orders.csv', header=true, all_varchar=true);

-- Step 2: one clock (IST), one spelling per city, proper number types
CREATE OR REPLACE TABLE typed AS
SELECT order_id, customer_id, store_id, rider_id, status, source_system,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
  END AS city,
  -- timestamps ending in Z are UTC: add 5h30m
  replace(rtrim(created_at,'Z'),'T',' ')::TIMESTAMP
    + CASE WHEN ends_with(created_at,'Z') THEN INTERVAL '330 minutes' ELSE INTERVAL '0 minutes' END AS ts_ist,
  gmv::DOUBLE AS gmv, discount::DOUBLE AS discount, delivery_fee::DOUBLE AS delivery_fee,
  nullif(promo_code,'') AS promo_code,
  promised_minutes::DOUBLE AS promised_minutes,
  nullif(delivered_minutes,'')::DOUBLE AS delivered_minutes,
  lower(is_test)='true' AS is_test
FROM raw;

-- Step 3: the same order logged twice (app + legacy_pos) is one order
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM typed
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system) = 1;

-- Step 4: drop test orders
CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;

-- Step 5: one row per delivered order, with its refund attached (refund ids end in -R)
CREATE OR REPLACE TABLE orders AS
WITH refunds AS (
  SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
  FROM clean WHERE status='REFUNDED' GROUP BY 1)
SELECT c.*, coalesce(r.refund,0) AS refund,
  CASE WHEN hour(ts_ist) < 4 THEN 'night' ELSE 'day' END AS band,
  ts_ist >= TIMESTAMP '2026-09-28' AS since_launch
FROM clean c LEFT JOIN refunds r USING (order_id)
WHERE c.status='DELIVERED';
