---
description: Full check before a merge request — asymmetry-hunter and claims-auditor, then de-validator for the numbers and de-reviewer for the standards. Args - [range] [--quick] [--plan PATH]. Default range is main..HEAD.
---
Run the full verification chain on the current branch and produce one PASS/FAIL table. You are the implementer being
checked, so you run the checks; you do not judge your own work.

Arguments: `$ARGUMENTS`

## 0. Scope

- Range: the first argument that is not a flag, else `<default branch>..HEAD`. On the default branch, use the working tree.
- `--quick`: skip stage 2. Also skip it when the range changes only documentation.
- `--plan PATH`: the plan for the validator. If absent, look in the plans folder from `.claude/de-profile.md`.
- Print `git diff --stat <range>` first. Say if there are uncommitted changes: they are not covered.

## 1. Claims file

Write `gate-claims.md` in a scratch folder outside the repository, with facts only and no reasoning:

- what changed: files, tables, columns;
- every claim about the change, one line each: row counts, "unique on X", "matches Y";
- how to reproduce each claim: table, window, filters.

Checkers receive this file and the range. **Never paste the conversation into a checker's prompt:** it would repeat your
reasoning instead of testing it.

## 2. Stage 1 — structure, in parallel

- Agent `asymmetry-hunter`: the range.
- Agent `claims-auditor`: the range and the claims file.

## 3. Stage 2 — data

Agent `de-validator`: the range, the plan, the claims file, and "Recompute every claim independently, read-only. Verdict
PASS or FAIL with evidence."

## 4. Stage 3 — standards

Agent `de-reviewer`: the repository path and the range.

## 5. One round of fixes

- For every finding: fix it, or write one line why it is a false alarm. Never drop one silently.
- After a fix, rerun only the stage that found it, once. If the fix changed logic that produces numbers, rerun stage 2 too.
- Still failing → stop and report FAIL. The user decides.

## 6. Report

| Stage | Verdict | Findings | Fixed | Rejected, with the reason |
|---|---|---|---|---|

Then: overall PASS or FAIL, every UNVERIFIED item, what a human still has to judge (business meaning, access tier), and the
next command. Do not push, open a request or merge unless the user already asked for it.
