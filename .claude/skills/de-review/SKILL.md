---
name: de-review
description: Lint a data engineering diff against the de-* standards — SQL and model conventions, extract-load boundaries, naming, git hygiene, documentation and metadata — and return a violations table with severities. Triggers — before a push or merge in a data repo, given a repo path and a diff range. Read-only — it reports, it never edits.
---

# de-review — standards linter

Input: a repo path and a diff range. Check **only the changed files**
(`git diff --name-only <range>`), never the whole repository.

Read the standards first: `.claude/de-profile.md`, then `de-warehouse-standards`, `de-sql-models`,
`de-python-service`, `de-ci-cd`, and for portal changes `de-bi-portal` and `de-dashboard-ui`. Their
rules take precedence over the checklist below.

## Checklist

1. **SQL** — no `SELECT *` in final tables; a pruning filter on every large table; no `LIMIT` used to
   save money; `snake_case`; named CTEs, each with a comment that says why it exists; table prefixes.
2. **Model config** — table and column descriptions present; the right schedule tag; the dedup rule
   visible in the code; a uniqueness test for every incremental model; the key in the config equals
   the grain of the query.
3. **Python extract-load** — jobs only extract and load; business logic lives in SQL models. Secrets
   only from the secret store. A repeated run changes nothing. Retries on 429 and 5xx only. Staging
   names are unique per run.
4. **Naming** — suffixes and prefixes from `de-warehouse-standards`.
5. **Git hygiene** — the branch matches the task; no unrelated files; **no sensitive data in the
   diff**: exports, financial files, keys, personal data, even masked.
6. **Documentation** — if an entity changed, its knowledge page and runbook changed too. Cookbook SQL
   has been run.
7. **Portal** — registry entry, explicit access policy, relative links, lazy clients, no own login.
8. **Deploy order** — a consumer does not name a column that production does not have yet. Every paused
   schedule has an explicit resume step.

## The verdict — required format

| `file:line` | Rule (with the standard's name) | Severity | How to fix |
|---|---|---|---|

Severity is **BLOCKER** (the merge cannot proceed) or **WARN** (proceed, but record it).

Close with `BLOCKER: N, WARN: M → MERGE OK / MERGE BLOCKED`. You do not edit code.
