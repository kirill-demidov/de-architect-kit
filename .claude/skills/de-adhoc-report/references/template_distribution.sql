-- Distribution of customers by number of events. Standard SQL; adjust date functions to your platform.
-- Replace tables, the event and the bucket edges.

WITH cohort AS (
  -- who is counted: the denominator
  SELECT customer_id
  FROM dim_customer
  WHERE registration_dt >= DATE '2026-01-01'
    AND registration_dt <  DATE '2026-02-01'
),

metric AS (
  -- what is counted; event_dt is the pruning column
  SELECT customer_id, COUNT(*) AS events_cnt
  FROM fact_event
  WHERE event_dt >= DATE '2026-01-01'
    AND event_dt <  DATE '2026-03-01'
    AND event_name = 'report_opened'
  GROUP BY customer_id
),

base AS (
  -- LEFT JOIN keeps customers with no events
  SELECT c.customer_id, COALESCE(m.events_cnt, 0) AS events_cnt
  FROM cohort AS c
  LEFT JOIN metric AS m ON m.customer_id = c.customer_id
),

bucketed AS (
  -- bucket_order keeps the sort explicit
  SELECT
    customer_id,
    events_cnt,
    CASE WHEN events_cnt = 0 THEN 1 WHEN events_cnt <= 3 THEN 2 WHEN events_cnt <= 10 THEN 3 ELSE 4 END AS bucket_order,
    CASE WHEN events_cnt = 0 THEN '0' WHEN events_cnt <= 3 THEN '1-3' WHEN events_cnt <= 10 THEN '4-10' ELSE '11+' END AS bucket
  FROM base
)

SELECT
  bucket,
  COUNT(*) AS customers_cnt,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS customers_prcnt,
  SUM(events_cnt) AS events_total_cnt
FROM bucketed
GROUP BY bucket, bucket_order
ORDER BY bucket_order;
