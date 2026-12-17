---
name: de-adhoc-report
description: Answer a one-off analytical question from the warehouse, read-only — find the source, choose the layer, define the cohort, estimate the cost, run and explain. Triggers — "how many users did X", "distribution of Y", "split by segment", "one-off report", "quick number", when the answer is a query plus a table or chart and not a new mart. Any write is refused.
---

# de-adhoc-report — one-off analytics, read-only

Output: numbers the asker can trust, and the SQL they can run again. Commands, caps and large tables are in
`.claude/de-profile.md`.

## Read-only — a hard gate

This skill never changes data, tables or access, even when asked. Refuse and send the request to `de-architect`.
Use the read-only identity from the profile. Check every file before running it:

```bash
python3 .claude/skills/de-adhoc-report/scripts/sql_guard.py query.sql --require-filter events:event_dt
```

On Windows the command is `python` or `py`; the profile says which. Add one `--require-filter table:column` for each large table in the profile. The guard accepts one `SELECT` or
`WITH` statement without `SELECT *`. It catches mistakes; it does not replace a read-only identity, because a
function call can also have side effects.

## Loop

1. **Pin the question** in one sentence: who is counted, what is measured, over what period, split by what.
2. **Find the source. Search, do not recall.** Search table names, column names and descriptions in the metadata
   views, then read the knowledge page of the candidate.
3. **Choose the layer** from the ladder below.
4. **Check since when the data exists.** A large "0" bucket is often the age of an event, not behaviour.
5. **Write the query to a file** in a scratch folder.
6. **Guard, then estimate.** Over the cap → narrow the window or the columns first. Raise the cap only with the
   user's yes and the expected cost.
7. **Run** with the cap.
8. **Check** the result: total against a known number, NULL share, duplicates on the grain.
9. **Report** with the caveats.

## Layer ladder

| # | Layer | Go lower only if |
|---|---|---|
| 1 | `mng_` — ready aggregate | the slice or metric is not there |
| 2 | `fact_`, `dim_` | no fact carries the metric (searched by column) |
| 3 | `stg_`, `mrr_` | nobody parses the event yet |
| 4 | raw | — |

Raw data is allowed when nobody parses the event, when the mart dropped the field, when the mart lost the grain, or
when you reconcile the mart itself. "Faster to write" and "did not find it at once" are not reasons. In raw data you
also own deduplication, test accounts, bots and identity matching. Say in the report what you did about each.

## Cohort

Two questions, two denominators:

- *"distribution over all customers"* → start from the customer table, `LEFT JOIN` the metric, NULL becomes 0.
- *"distribution over customers who did X"* → start from the metric.

Zero is meaningful only if everyone in the cohort **could** have produced the event: same platform, a version that
sends it, active in the period.

Buckets cover everything and do not overlap. Sort them explicitly, because `'10+'` sorts before `'4-10'` as text.
Template: `references/template_distribution.sql`.

## Report

- A short answer first, then a table with counts **and** percentages.
- Unmatched rows are their own line, never dropped silently.
- State the cohort, the period and time zone, the sources, the cost, and what "0" and "unknown" mean.
- Separate facts from interpretation. A correlation is not a cause.
- Attach the SQL.
- The same question a third time is a mart or a report: suggest `de-architect`.
