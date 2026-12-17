---
name: de-sql-models
description: Tool-neutral conventions and hard-won lessons for SQL transformation models (dbt, Dataform, SQLMesh or plain procedures) — incremental keys, deduplication, retractions, late data, full refresh safety, tests and anomaly alerts. Triggers — authoring or reviewing a SQL model, an incremental or MERGE failure, duplicates or missing rows in a mart, a flapping data test, or the transformation part of a data plan. Pair with de-warehouse-standards for cost rules.
---

# de-sql-models

How each tool spells these ideas is in `references/tools.md`. The tool and its commands for this repo
are in `.claude/de-profile.md`.

## 1. Baseline

- One domain, one folder. Layers: `mrr_` → `stg_` → `dim_` / `fact_` → `mng_`, with `v_` views on top.
- Reference other models only through the tool's reference function. No hardcoded environment names.
- Declare each external source once for the whole project.
- Record for every model: table, view or incremental, **and why**. The default is a full table; choose
  incremental when the rebuild is measurably too slow or expensive.
- Every table and column has a description.
- Verify a new file by building **that model only**, never its whole tag.

For an incremental model decide before writing SQL:

| Decision | Question |
|---|---|
| Key | What makes a row unique? Can any part be NULL? |
| First load | How much history does the first run read? |
| Window | How many days does each run re-read? Real lateness plus a margin |
| Dedup | Which copy wins, and by which clock? |
| Retractions | What happens to a row that disappeared from the source? |
| Full refresh | Can it be repeated, or does it destroy history? |

## 2. Incremental models

### A unique key is a promise, not deduplication

The key in the config tells the tool which rows to match. It never removes duplicates from the incoming
rows. One duplicate either fails the run and everything downstream, or silently doubles a value, depending
on the engine.

**Rule:** deduplicate on exactly the same key, as the last step of the model. If the key comes from
outside (a client id, a vendor id), assume a duplicate will come. Ask "what happens when a duplicate
appears", not "are there duplicates today".

**Limit:** this deduplicates only inside the window. A copy that arrives after the window is a separate
case; measure how often it happens.

### Columns that can split the key

Extra identity columns in `GROUP BY` can turn one key into two rows. Group by the key only, and choose the
other attributes explicitly.

### NULL in a key

`NULL = NULL` is not true, so a row with a NULL key never matches and is inserted again on every run.
Replace NULL with an explicit value (`'unknown'`, `'n/a'`), and use **the same spelling** in every model
that joins on it.

### An upsert does not delete

If the source removes a row, or the row moves to another key because a dimension was re-resolved, the old
version stays forever. The symptom often appears in another model.

**Fix:** delete and rewrite the whole window in one atomic operation. The delete boundary and the source
filter must be identical, in the same time zone. If delete and insert are separate steps, a failure between
them leaves a hole: use a transaction or a partition replace.

### Cumulative and "first ever" columns

A window function over the last few days does not know the past. The upsert then overwrites the right total
with a partial one.

**Fix:** read the last stored value before the window from the table itself and use it as the seed. For
`first_seen_ts`, combine the new rows with the stored row and aggregate again.

### Counters over an overlapping window

Adding "new" activity to a stored counter counts re-read days twice. Keep a daily table with one row per
entity and day, and compute counters from it.

### Attributes set at the start of life

A registration source or a first choice leaves the window long ago. Keep it in its own table at the entity
grain and join it. Do not widen the fact's window to reach it.

### Full refresh is not "the same, but clean"

- If raw data expires, a refresh loses history.
- Forward-filled values come out different.
- A changed partitioning or clustering may make the rebuild fail.

Protect such a model from full refresh, and repair a bad period by rebuilding only that period.

### Changing the grain

Four places change together: the description, every `GROUP BY`, the dedup key, and the unique key in the
config and tests. A reviewer reads all four.

### Adding a column

Merge the code first, then alter or refresh the table. If the table changes first, the old scheduled code
runs against the new schema. Rebuild only the model that needs the column, not its heavy staging.

### Late data

Measure the delay (`received_ts − event_ts`) per source, then choose the window or the repeated passes from
that distribution. One helper owns the window, and the read filter, the upsert filter and the test all use
it. Any share measured before the last pass is a lower bound.

## 3. Joins

- **Check a key on real data before building on it.** Measure the match rate. The "obvious" key can match
  nothing.
- **Totals that agree do not prove a join.** `us` against `US` gives zero matches and no error.
- **Deduplicate a dimension before joining it.** One double row in a catalog multiplies the facts.
- **Cross-pipeline foreign keys drift today.** Two schedules are minutes apart. Test them on settled days.
- **Rank first, filter "unknown" second.** Removing unknown rows before a first-touch ranking promotes the
  second touch to first.
- **Flags such as `is_current` need a full tiebreak** and a test for exactly one row per entity.
- **Two environments in one table:** the environment is part of every key, join, window and distinct count.

## 4. Sources

- **Vendor feeds resend rows as they mature.** Count rows per business key and snapshot. An exact multiple
  (2×, 4×) of the expected volume means versions. Deduplicate on the latest snapshot **and** version.
- **A field may not exist for the whole history.** Find its first real date, add a fallback, and write the
  date into the description.
- **Two senders can report one event** with different fields. Compare their field sets before calling one of
  them junk.
- **A row count can match while money is wrong.** A period loaded twice adds its costs twice. Compare raw
  rows with distinct business keys per period.
- **A status is not a payment.** Find the field that confirms the money moved.
- **A second source of the same metric is a new column,** never an `UPDATE` of the first. Keeping both is how
  you prove they agree.
- **Before calling something a source limitation,** read the source's documentation and make a direct
  request. Your own old code is not evidence.
- **An increment and an absolute level do not add up.** When a format switches from "+1" to "level = 7",
  the first level already includes earlier steps.
- **A spreadsheet as config** works when a non-engineer owns the values: typed schema, read-only access for
  the pipeline, a `LEFT JOIN` with defaults, dedup on the key, and a test for keys that match nothing.

## 5. Marts

- **Fine grain under a trusted total.** Add one remainder row per coarse key: total minus the sum of the fine
  rows. The sum then holds by construction, and unattributed money stays visible.
- **Cohort tables.** Put acquisition metrics only on day zero, so a plain sum does not multiply them.
- **Subtotals with grouping sets.** Replace NULL in the data with `'unknown'` first, or it collides with the
  NULL that means "all".
- **Expected against observed.** Use a `FULL OUTER JOIN` and name each outcome: `ok`, `expected_only`,
  `observed_only`, `not_measured`. A `LEFT JOIN` hides half of the gaps.
- **Estimates are labelled.** Publish a range and an `is_estimate` flag, and say in which direction it errs.
- **A column starts where its input starts.** NULL before that date, never zero.

## 6. Tests

Every incremental model has a uniqueness test:

```sql
SELECT order_id, COUNT(*) AS rows_cnt
FROM fact_orders
GROUP BY order_id
HAVING COUNT(*) > 1
```

Minimum set: unique key, no NULL in the key, freshness, totals against a reference, share of unmatched
joins.

**Two kinds of test, two schedules.**

- A **gate** says "this build is wrong": duplicates, NULL keys. Zero tolerance, runs with the model, blocks
  consumers.
- A **detector** says "the world moved": a share dropped, a volume jumped. Runs once a day on settled data,
  blocks nothing, sends a message. A detector on an hourly run is red for weeks and teaches people to ignore
  red.

**Thresholds come from data.** Take the distribution (for example p95), write the measurement and its date
next to the number, and review it when the window grows. Zero was never the right guess because it "felt
right".

**Show the test going red.** Replay it on a known incident. A test that has never failed on purpose is not
tested.

**The check runs at the speed of the thing it watches.** "Nothing arrived for 15 minutes" is noise on a feed
that is quiet for three hours every night.

## 7. Anomaly alerts

1. **Replay first.** Run the candidate rule over past weeks and show the owner incidents per day for several
   thresholds. Then the threshold is a decision, not a guess.
2. **Percent is not enough.** Also require a minimum volume, and that the value leaves its own past range or
   is statistically significant.
3. **Look at who fires.** Often it is one artificial bucket, such as `unknown`. Exclude it; do not raise the
   threshold for everyone.
4. **Score only complete periods,** bounded by the data that really arrived, not only by the clock.
5. **Clean the reference side.** Bots, tests and cancelled rows in the denominator look like a drop.
6. **A relative rule is blind to a gap that was always there.** Show the level too.
7. **One message per incident,** with the entity and the numbers in it. See `de-python-service`, alerts.

## 8. Migrating or replacing a model

- Run the old and the new side by side, and compare on settled days.
- Reproduce the reference's own definition before declaring a difference.
- Compare key coverage first, values second.
- When they differ, check the raw data. The old one is not automatically right.
- Before a rebuild, check the job history for other writers. A warehouse table usually has no lock for a
  whole task.
- Switch consumers last, and keep the old table until the new one has passed one full cycle.

## 9. Trust the effect, not the absence of an error

- Zero compile errors does not prove that the SQL is the SQL you wrote. Read the compiled query.
- A green deploy does not prove the new version runs. Check the revision.
- A schedule that never started leaves no failed run. Alert on "expected but absent", from something that
  does not depend on the same scheduler.
- A changed description may not reach an existing incremental table. Check the live schema.
