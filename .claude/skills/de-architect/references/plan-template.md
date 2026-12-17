CREATED: <date>

# <Task name>

Tracker: <link or none>

## Goal

<One or two sentences: the decision this supports and who makes it.>

## Scope

- In: <...>
- Out: <...>

## Definitions

| Metric | Exact definition | Excludes | Unit, time zone |
|---|---|---|---|
| | | | |

## Sources

| Table or API | Grain | Pruning column | Populated since | Resends or corrects past rows? |
|---|---|---|---|---|
| | | | | |

## Design

| Object | Type and why | Grain | Key | Dedup rule | Reprocessing window | Full refresh safe? |
|---|---|---|---|---|---|---|
| | | | | | | |

Estimated cost of the first build: <...>. Of each run: <...>.

## Steps

1. **What:** <...> **How:** <...>
2. **What:** <...> **How:** <...>

## Validation points

Every line is checked independently by `de-validator`.

| # | Claim that must hold | Reference | Slice | Tolerance and why |
|---|---|---|---|---|
| 1 | Zero duplicates on the declared key | the table itself | whole table | 0 |
| 2 | <total> equals <reference> | <trusted source> | per month and <dimension> | <...> |

## Access and delivery

Readers, access tier, new grants, deploy order, rollback.

## Documentation

Knowledge page, runbook, lessons for the shared standard.

## Open questions

| Question | Working answer | Owner |
|---|---|---|
| | | |

## AFTER IMPLEMENTATION

<Filled in by `de-build`: what was done, files, objects, measured numbers, deviations agreed.>
