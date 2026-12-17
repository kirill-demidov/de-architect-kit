# Tool translation

Check the exact syntax for your version and adapter.

| Idea | dbt | Dataform | SQLMesh |
|---|---|---|---|
| Reference a model | `{{ ref('m') }}` | `${ref("m")}` | the plain model name |
| Declare a source | `sources:` in YAML, `{{ source() }}` | `type: "declaration"` | external models |
| Incremental model | `materialized='incremental'` | `type: "incremental"` | `INCREMENTAL_BY_TIME_RANGE`, `INCREMENTAL_BY_UNIQUE_KEY` |
| Upsert key | `unique_key` | `uniqueKey` | `unique_key` in the kind |
| Only on an increment | `{% if is_incremental() %}` | `${when(incremental(), ...)}` | `@start_ds`, `@end_ds` bounds |
| The table itself | `{{ this }}` | `${self()}` | the model's own name |
| Rewrite a window | `insert_overwrite` or `microbatch` strategy, where the adapter supports it | delete in `pre_operations` | default behaviour of the time-range kind |
| Protect from full refresh | `full_refresh: false` | `protected: true` | `disable_restatement true` |
| Test | generic, singular and unit tests | `type: "assertion"` | audits and unit tests |
| Compile only | `dbt compile --select m` | `dataform compile` | `sqlmesh render m` |
| Build one model | `dbt build --select m` | `dataform run --actions m` | `sqlmesh plan --select-model m` |
| Write descriptions to the warehouse | `persist_docs` | `description`, `columns` in config | comments from the model definition |
| Isolated dev copy | target schema | schema suffix, workspace | virtual environments |

## Without a tool

Plain SQL scripts or procedures work if the repository supplies what the tool would:

1. An explicit order of steps in one file.
2. One transaction, or a build-aside-and-swap, for each table.
3. Tests as `SELECT` queries that must return zero rows, run by the same scheduler.
4. A log table: step, start, end, rows, status.
5. Environment names as parameters.
