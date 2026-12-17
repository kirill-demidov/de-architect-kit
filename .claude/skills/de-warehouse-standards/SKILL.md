---
name: de-warehouse-standards
description: Vendor-neutral data warehouse standards — cost control, pruning, query hygiene, column naming, layers, history tables, deduplication and alert thresholds — with a per-platform translation table (BigQuery, Snowflake, Databricks, Redshift, ClickHouse, PostgreSQL). Triggers — writing or reviewing any warehouse SQL, a query cost or speed concern, designing a table, or the storage part of a data plan.
---

# de-warehouse-standards

The rules are the same on every warehouse; the commands differ. Commands, limits and the list of large
tables are in `.claude/de-profile.md`. How each rule looks on a platform is in
`references/platforms.md`.

## 0. Critical rules

1. **Never read a large table without a filter on its pruning column.** The pruning column is the
   partition, cluster, sort or index column that lets the engine skip data.
2. **No `SELECT *` in models and final tables.** Columnar engines charge for every column read, and a
   new source column must not change your table silently.
3. **`LIMIT` is not a cost control.** Many engines read everything first. To explore, narrow the window
   and the columns, or use sampling.
4. **Estimate first, then run with a cap.** Every heavy query gets an estimate, and the run itself has a
   hard limit on bytes, time or credits.
5. **Judge cost by what is read, not by what is returned.** A selective `WHERE` on a column the engine
   cannot prune by makes the result small, not the scan.
6. **Write the window bound where the planner can see it.** A literal or an expression of the current
   date prunes. A bound from a subquery or a variable often does not. Check the plan.

## 1. Before a heavy query

- [ ] The estimate is recorded
- [ ] The pruning filter is in the final query
- [ ] Only the needed columns are read
- [ ] The query was tested on one day of data
- [ ] The execution plan shows no repeated scan of the same large table
- [ ] The intermediate result is stored if it will be read more than twice

## 2. SQL style

- `snake_case` for columns, aliases and CTEs.
- Named CTEs instead of nested subqueries. A comment above each CTE says why it exists.
- A CTE never has the same name as one of its columns: in some dialects the name then means the whole
  row.
- An aggregate alias differs from its source column (`SUM(amount) AS amount_sum`): otherwise `HAVING`
  can resolve to the alias.
- Approximate distinct counts are fine for exploration, never for money or a published metric that must
  reconcile.
- After any "safe" cast or parse, count the NULLs once. A silent NULL reads as "no data".
- Timestamps are stored in UTC. A date column states its time zone in the description.

## 3. Names

| Suffix | Meaning | Example |
|---|---|---|
| `_id` | business key | `customer_id` |
| `_pk` | unique key of the row (surrogate or composite) | `offer_pk` |
| `_ts` | timestamp | `created_ts` |
| `_dt` | date | `order_dt` |
| `_name` | human-readable name | `country_name` |
| `_cnt` | count | `orders_cnt` |
| `_usd`, `_eur` | money converted to that currency | `revenue_usd` |
| `_org` | money in the original currency | `revenue_org` |
| `_avg`, `_med` | average, median | `latency_med` |
| `_prcnt` | percent, 0–100 | `conversion_prcnt` |
| `is_` (prefix) | boolean | `is_active` |

| Table prefix | Layer |
|---|---|
| `mrr_` | raw data as the source sent it, flattened |
| `stg_` | cleaned and deduplicated intermediate data |
| `dim_` | dimension; `dim_*_scd` keeps history |
| `fact_` | events or measurements at a fixed grain |
| `mng_` | ready aggregate for a dashboard |
| `v_` | view |

Rules:

- **One object, one name.** The same thing is not `region` in one table and `geo` in another.
- Money always carries its currency in the name, and the description says gross or net.
- Check the value domain before naming a column `is_*`: a bit mask is not a boolean.
- Metadata is written in one language, set by the team.
- Do not rename existing tables to fit the standard; that breaks consumers. Apply the standard in a
  `v_` view on top.

If the team already has another convention, record it in the profile and follow that one.

## 4. Table design

- Partition or cluster by the **business date** that consumers filter by, not by load time. Keep a
  separate `loaded_ts` for freshness checks.
- Choose clustering or sort columns from real filters and joins.
- Small tables need no partitioning.
- Settle the physical layout before the first production build. Changing it later usually means
  rebuilding the table.
- Every temporary table has an expiry.
- Declared primary and foreign keys are **not enforced** on most warehouses. A test enforces them.

## 5. Deduplication

Decided before development and recorded in the plan: the key, the tiebreaker, the place.

| Situation | Strategy |
|---|---|
| The source can send duplicates | `ROW_NUMBER()` in the `stg_` layer |
| Incremental SQL model | `ROW_NUMBER()` on the key **and** an upsert on the same key |
| A job reloads a period | replace the whole period atomically |
| A job writes to an operational database | upsert by a unique key |
| Unique by nature | say why, and add a uniqueness test anyway |

Portable form:

```sql
WITH ranked AS (
  -- keep the latest received copy of each event
  SELECT
    event_id, customer_id, amount_usd, event_ts, received_ts,
    ROW_NUMBER() OVER (
      PARTITION BY event_id
      ORDER BY received_ts DESC, event_ts DESC
    ) AS rn
  FROM raw_events
  WHERE event_dt >= DATE '2026-01-01'
)
SELECT event_id, customer_id, amount_usd, event_ts, received_ts
FROM ranked
WHERE rn = 1
```

Order by the **receive** time. When a sender corrects a row and sends it again, the correction must
win, and the sender's own clock cannot decide that.

## 6. History (SCD type 2)

| Column | Meaning |
|---|---|
| `_pk` | key of the version |
| `_id` | business key, the same in all versions |
| `ts_from` | start, inclusive |
| `ts_to` | end, exclusive; NULL for the current version |
| `is_current` | true for the current version |

```sql
LEFT JOIN dim_plan_scd AS s
  ON f.customer_id = s.customer_id
 AND f.event_ts >= s.ts_from
 AND (f.event_ts < s.ts_to OR s.ts_to IS NULL)
```

Build `_pk` from the business key and `ts_from`, not from a random id: a rebuild must give the same key.
Test that versions do not overlap and that each `_id` has at most one current row.

## 7. Metrics

- **A ratio is a sum over a sum, over the same rows and days.** Never divide a total of one window by an
  average of another.
- **Distinct counts and percentiles do not add up.** Keep the entity in the grain, or compute every
  needed slice.
- **NULL is "unknown", zero is "measured and nothing".** A derived column is NULL before its input
  starts.
- **Define a metric once.** Two implementations need a test that compares them.
- **Check the currency and the basis** of every money column before labelling it.

## 8. Starting thresholds

Starting points only. Replace them with numbers from your own history.

| Metric | Warning | Critical |
|---|---|---|
| Freshness against the agreed time | > 60 min | > 180 min |
| Row count against the 7-day baseline | −20% | −40% |
| Duplicates on a declared key | any | any |
| Run time against baseline | +30% | +60% |
| Cost against the 7-day average | +20% | +40% |

A threshold is calibrated when it stays silent on healthy history **and** goes red on a known incident.

## 9. Read-only access for agents

"The prompt says read-only" is not a control. Use two layers:

1. **Identity.** A separate account that can only `SELECT`, with a cap on query cost or time.
2. **Path.** One way to run queries: check, estimate, run with the cap.
   `de-adhoc-report/scripts/sql_guard.py` does the check.

The guard catches mistakes; the identity is what actually protects the data.

## 10. Lessons

**A pooled bill hides its users.** One shared cluster or reservation gives one bill line. Split it by each
identity's share of compute and keep an `unattributed` row, so every day still adds up to the bill. Job
history often stores a script and its statements as separate rows: sum one level only.

**An expensive column read every hour.** If an attribute is stable for an entity, read it once a day into a
small dictionary table and join it. Check "one value per entity" on data first.

**A location or region mismatch** between a bucket and a warehouse can rule out external tables. Check it
before designing.

**A large result read row by row is slow.** Use the platform's bulk export or its columnar read interface.
