---
name: de-build
description: Implement an already-approved data engineering plan — SQL models, Python jobs, warehouse objects, deployment — then verify it, document the result in three places and hand it to validation. Triggers — an approved plan file exists and the work is ready to be built. Never for planning, and never without an approved plan. Runs after de-architect and before de-validate.
---

# de-build — implement an approved plan

## Precondition — a hard gate

You must be given the path to an **approved** plan: a `plan.md` with an `APPROVED` line in its
header. If there is none, **stop and refuse to implement**: the plan comes first, through
`de-architect`. Read `.claude/de-profile.md` for every command, limit and path.

## Step 1 — implement

Re-read the plan before starting, and implement exactly what it describes.

If a discovery changes the plan, **stop, describe it, and return to planning**. Do not silently
deviate.

Build in dev when the profile has one. When there is only one analytical environment, build new
objects beside the old ones and switch consumers last.

## Step 2 — verify

- **SQL model:** compile, estimate the cost, then build **only that model**, never its whole tag.
  Check pruning, row counts, duplicates on the key, and a second run: an incremental model must give
  the same result when run twice.
- **Python job:** lint, tests, and a local run where feasible. Run it twice and compare the target.
- **Portal report:** the checks in `de-bi-portal`.
- **Descriptions:** measure every description against the platform's limit in the profile before the
  push. Some tools report an overlong description only at run time.
- **Observable effect:** look at the live table, the live schema, the deployed revision. "No error"
  is not evidence.

Add an `AFTER IMPLEMENTATION` section to the plan: what was done, objects, measured numbers.

## Step 3 — document the result in three places

Without this the task is not done. Knowledge is split by nature and never duplicated.

**(a) Knowledge page — what it is.** Contents: purpose and grain, schema with descriptions, data flow
and sources, dedup and incremental strategy, known limits, consumers, SQL cookbook.

**The SQL cookbook is mandatory for a mart:** business question → SQL, at least five pairs, real table
and column names, and **every query run and checked** before it is written down.

**(b) Reusable lessons — how to do it again.** Only what generalises beyond this entity, added to the
shared standard as problem → cause → fix.

**(c) Runbook — how this one runs.** Next to the code: objects and tests, schedule, exact commands to
run and verify, cost, alerts, how to backfill, how to roll back.

Rule of thumb: a fact about the data → (a); a lesson a future entity would reuse → (b); a detail true
only of this pipeline → (c). If unsure, (c). Extending an existing entity means updating its pages,
not creating new ones.

## Step 4 — report and hand over

Write an implementer's report with facts only: objects changed, every numeric claim, and how to
reproduce each one (table, window, filters). Pass the report and the plan path to the `de-validator`
agent. Do not include your reasoning: the validator must stay independent.

After PASS, add `DONE & IMPLEMENTED | <date>` to the plan header and rename the file to
`DONE-plan.md`.

## Git discipline

- **Before every commit, run `git branch --show-current`** and check that the branch belongs to this
  task. Parallel sessions can switch branches in a shared working tree.
- **Stage explicit paths.** `git add -A` sweeps someone else's work into your commit.
- Prefer a separate worktree for each task.
- Never push without the user's instruction, and never merge.
- **No pushes to a branch after its request was merged.** With squash merges such a commit never
  reaches the main branch and nobody notices. A follow-up is a new branch from a fresh main.

## Standards

Query rules come from `de-warehouse-standards`, model rules from `de-sql-models`, services from
`de-python-service`, deployment from `de-ci-cd`. Secrets only through the secret store.
