CREATED: 2026-01-12
APPROVED | 2026-01-13

# net-revenue-daily

**English** · [Русский](plan.ru.md)

Tracker: none. This is an invented example that shows the level of detail, not a real project.

## Goal

Store managers see every morning which stores lost net revenue against last week, and decide where to call first.

## Scope

- In: a daily mart, one portal report, history from 2025-01-01.
- Out: forecasts, revenue by employee.

## Definitions

| Metric | Exact definition | Excludes | Unit, time zone |
|---|---|---|---|
| Net revenue | paid amount − refunds, by the date of each operation | taxes, test orders, unpaid orders | USD at the operation-day rate, UTC |
| Orders | distinct paid `order_id` | test orders | count |

## Sources

| Table or API | Grain | Pruning column | Populated since | Resends or corrects past rows? |
|---|---|---|---|---|
| `raw.payments` | one payment event | `event_dt` | 2024-06-03 | resends duplicates within 2 days |
| `raw.refunds` | one refund | `event_dt` | 2024-06-03 | a refund arrives up to 30 days after the order |
| `dim_store` | one store | — | — | edited by hand |

## Design

| Object | Type and why | Grain | Key | Dedup rule | Reprocessing window | Full refresh safe? |
|---|---|---|---|---|---|---|
| `stg_payment_operations` | incremental: a full read is too expensive | one payment or refund | `operation_id` | latest `received_ts` | 3 days | yes, raw is kept forever |
| `mng_net_revenue_daily` | table: small, cheap to rebuild | day × store | `order_dt`, `store_id` | inherited, plus a uniqueness test | whole table | yes |

A refund is booked on its own date, so a late refund does not change past days.

Estimated cost: measured with the estimate command before the first build and written here.

## Steps

1. **What:** build `stg_payment_operations`. **How:** union payments and refunds with one sign rule, remove test orders in
   both branches, dedup on `operation_id`, rewrite a 3-day window in one transaction.
2. **What:** build `mng_net_revenue_daily`. **How:** aggregate staging, `LEFT JOIN dim_store`, a missing store becomes
   `'unknown'`.
3. **What:** tests. **How:** uniqueness and NULL keys as gates; a daily detector for the share of `'unknown'` stores.
4. **What:** the portal report `net-revenue`. **How:** `de-bi-portal` section 4, a chart of 30 days and a table of stores.
5. **What:** documentation. **How:** knowledge page with five checked queries, runbook next to the model.

## Validation points

| # | Claim that must hold | Reference | Slice | Tolerance and why |
|---|---|---|---|---|
| 1 | Zero duplicates on the key | the table itself | all history | 0 |
| 2 | Net revenue equals the finance report | closed months of the finance report | month × country | 0.5%: finance uses monthly rates |
| 3 | Refunds and payments exclude the same test orders | `raw.*` | last 90 days | 0 |
| 4 | The share of `'unknown'` stores is below 1% | `dim_store` | per month | 1%: new stores appear a day late |
| 5 | The report shows the same total as the mart | `mng_net_revenue_daily` | last 30 days | 0 |

## Access and delivery

Readers: store managers and finance. Tier `tier-money`, agreed with the finance lead on 2026-01-13. The portal's identity
needs read access to the new mart. Order: mart first, report second. Rollback: remove the registry entry, then the model.

## Documentation

Knowledge page `net-revenue-daily`, runbook `docs/net-revenue-daily.md`.

## Open questions

| Question | Working answer | Owner |
|---|---|---|
| Do gift cards count as revenue when sold or when used? | when used | finance lead |
