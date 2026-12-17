# DE profile

Single source of platform facts for every `de-*` skill and agent. The skills say **what** must be
true; this file says **how** it is done here. Copy it to `.claude/de-profile.md` and fill it in.

Never put secrets here: names of secrets are fine, values are not. Write `none` when something does
not exist, and leave `TODO` when it is not known yet. A skill that needs a `TODO` value stops and asks.

## 1. Warehouse

| Field | Value |
|---|---|
| Platform and edition | TODO (BigQuery / Snowflake / Databricks / Redshift / ClickHouse / PostgreSQL / ...) |
| What the bill counts | TODO (bytes scanned / compute time / fixed capacity) |
| Production database or project | TODO |
| Dev environment | TODO (or `none`: one analytical environment) |
| Time zone of date columns | TODO (default UTC) |
| How to refer to a table | TODO (for example `database.schema.table`) |

## 2. Commands

Write the exact commands. `{file}` is a path to a `.sql` file.

| Purpose | Command |
|---|---|
| Run Python on the developers' computers | TODO (`python3` on macOS and Linux, `python` or `py` on Windows) |
| Show the current identity | TODO |
| Estimate a query without running it | TODO |
| Run a read-only query, with a cost or time cap | TODO |
| Show a table's live schema and descriptions | TODO |
| List recent jobs that wrote to a table | TODO |

**Read-only identity for verification:** TODO (role or account with `SELECT` only)

## 3. Limits

| Field | Value |
|---|---|
| Cap for an ad-hoc query | TODO (bytes, seconds or credits) |
| Cap that needs the user's explicit yes | TODO |
| Maximum length of a table or column description | TODO |

## 4. Large tables

Tables that must never be read without a filter on the pruning column.

| Table | Pruning column | Size | Notes |
|---|---|---|---|
| TODO | TODO | TODO | TODO |

## 5. Transformations

| Field | Value |
|---|---|
| Tool | TODO (dbt / Dataform / SQLMesh / stored procedures) |
| Repository and models folder | TODO |
| Compile | TODO |
| Build exactly one model | TODO |
| Run the tests of one model | TODO |
| Tag or selector of the scheduled run | TODO |

## 6. Services and delivery

| Field | Value |
|---|---|
| Where Python jobs run | TODO |
| Scheduler | TODO |
| Secret store | TODO |
| Infrastructure as code that owns access grants | TODO (or `none`: who grants access by hand) |
| Git host and default branch | TODO |
| Branch naming | TODO |
| Who merges | a human, always |

## 7. BI portal

| Field | Value |
|---|---|
| Kind | TODO (own portal from `portal-starter` / Metabase / Superset / Looker / Power BI / none) |
| URL | TODO |
| Repository and portal folder | TODO |
| Authentication in front of it | TODO |
| Identity that reads the warehouse | TODO |
| Access tiers and their groups | TODO |
| Interface languages | TODO (for example `en`, or `ru` + `en`) |

## 8. Documentation and people

| Field | Value |
|---|---|
| Knowledge base (what an entity is) | TODO |
| Runbooks (how it runs) | TODO (default: `docs/` in the owning repository) |
| Plans folder | `plans/` |
| Task tracker | TODO |
| Alert channel | TODO |
| Data owners by domain | TODO |
