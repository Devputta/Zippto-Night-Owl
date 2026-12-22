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
