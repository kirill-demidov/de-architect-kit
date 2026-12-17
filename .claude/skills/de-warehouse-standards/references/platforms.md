# Platform translation

How the rules of `de-warehouse-standards` look on common platforms. Versions and editions differ:
check the exact syntax in the documentation of your version before relying on it.

## Cost and safety

| | Estimate without running | Hard cap | Job history |
|---|---|---|---|
| **BigQuery** | `bq query --dry_run` (bytes) | `--maximum_bytes_billed` | `INFORMATION_SCHEMA.JOBS` |
| **Snowflake** | `EXPLAIN` (partitions and bytes assigned) | `STATEMENT_TIMEOUT_IN_SECONDS`, resource monitor, small warehouse | `SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY` |
| **Databricks SQL** | `EXPLAIN COST` | `STATEMENT_TIMEOUT`, warehouse size | `system.query.history` |
| **Redshift** | `EXPLAIN` (relative cost only) | `statement_timeout`, WLM query monitoring rules | `SYS_QUERY_HISTORY` |
| **ClickHouse** | `EXPLAIN ESTIMATE`, `EXPLAIN indexes = 1` | `max_bytes_to_read`, `max_execution_time` | `system.query_log` |
| **PostgreSQL** | `EXPLAIN` (never `EXPLAIN ANALYZE`: it runs the query) | `statement_timeout` | `pg_stat_statements` |

## Pruning and sampling

| | What prunes | Sampling |
|---|---|---|
| **BigQuery** | partition column, then cluster columns | `TABLESAMPLE SYSTEM` |
| **Snowflake** | micro-partitions, improved by `CLUSTER BY` | `SAMPLE` / `TABLESAMPLE` |
| **Databricks (Delta)** | liquid clustering, partitions, Z-order, file statistics | `TABLESAMPLE` |
| **Redshift** | sort key | no sampling clause; narrow the sort key range |
| **ClickHouse** | `ORDER BY` key, then `PARTITION BY` | `SAMPLE`, only if the table declares `SAMPLE BY` |
| **PostgreSQL** | declarative partitions, B-tree and BRIN indexes | `TABLESAMPLE` |

## Upsert and deduplication

| | Upsert | Two source rows for one key | Window filter |
|---|---|---|---|
| **BigQuery** | `MERGE` | the statement fails | `QUALIFY` |
| **Snowflake** | `MERGE` | fails by default; a session setting can make it pick one row | `QUALIFY` |
| **Databricks (Delta)** | `MERGE` | the statement fails | `QUALIFY` |
| **Redshift** | `MERGE`, or delete and insert in one transaction | the statement fails | `QUALIFY` |
| **ClickHouse** | no classic upsert: `ReplacingMergeTree`, or replace a partition | both rows stay until a background merge; read with `FINAL` or `argMax` | `QUALIFY` in recent versions, otherwise a subquery |
| **PostgreSQL** | `INSERT ... ON CONFLICT`, `MERGE` from version 15 | the statement fails | subquery, or `DISTINCT ON` |

Whatever the engine does, deduplicate **before** the upsert. The subquery with `ROW_NUMBER()` works
everywhere.

## Keys and recovery

| | Declared primary key | Undo a bad write |
|---|---|---|
| **BigQuery** | not enforced | time travel, 7 days by default |
| **Snowflake** | not enforced on standard tables | Time Travel, 1 day by default; `CLONE` before a risky change |
| **Databricks (Delta)** | informational | `RESTORE` to a version, until `VACUUM` removes its files |
| **Redshift** | not enforced | snapshots |
| **ClickHouse** | not a uniqueness constraint | backups; keep the old partition until checks pass |
| **PostgreSQL** | **enforced** | transaction rollback, point-in-time recovery |

## Platform-specific thinking

- **Bytes-billed** platforms punish wide and unfiltered reads. The lever is columns and partitions.
- **Compute-time** platforms punish long and frequent runs. The lever is warehouse size, auto-suspend and
  schedule. A query that reads little can still keep a warehouse awake all day.
- **Fixed-capacity** platforms punish everyone else. The lever is concurrency and off-peak scheduling.
- **A row store (PostgreSQL)** works as a warehouse up to a point: indexes matter more than columns, and
  heavy reports should not run on the primary that serves the product.

## Adding a platform

Answer six questions and add a row: how to estimate, how to cap, what prunes, what an upsert does with
duplicate source rows, whether keys are enforced, how to undo a write.
