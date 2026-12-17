---
name: de-dashboard-publish
description: Drive a new report onto the BI portal end to end — check the spec, scaffold, register, set access, verify locally, and hand a human the request text and the list of grants. Triggers — a report spec exists and the report has to reach the portal. Never merges and never grants access. Not for building marts, which belongs to de-architect and de-build.
---

# de-dashboard-publish

The checklist is `de-bi-portal` and it is the source of truth. This skill says how the work is driven: what must be
true before the start, what is in scope, and what a finished handover looks like.

## Preconditions — hard gates

1. **Read `.claude/de-profile.md` and `de-bi-portal`.** If the checklist and the portal's code disagree, stop and
   describe the difference.
2. **The spec is complete** (section 2 of `de-bi-portal`). Anything missing → stop and list it.
3. **The source mart exists** and its grain is known. If not → `de-architect`.
4. **The slug is free and legal.**

## Scope

**In:** the report's code, its registry entry, its access line, pinned libraries, local checks, a branch with commits,
the text of the request.

**Never:**

- merge;
- grant access to data or add people to a group;
- push or open a request unless the user asked for it;
- change another report or an existing library version;
- choose an access tier without the data owner's answer. Without it, leave the page on `default` and say so;
- build new tables.

## Workflow

1. **Prepare.** Read the checklist, check the spec, create a branch from a fresh main.
2. **Build.** Follow section 4 of `de-bi-portal` and the whole of `de-dashboard-ui`.
3. **Verify.** Every item of section 7. A check that could not run is **SKIPPED with a reason**.
4. **Hand over.** Commits, request text, and the grants a human must apply.

Then recommend: `de-validator` for the numbers on the page, `de-reviewer` for the diff.

## The report — required format

1. Branch, commits, files.
2. Definition of done: item → done or SKIPPED with the reason → how it was checked.
3. The request text, ready to paste.
4. Grants needed, or "none — the source is already readable".
5. Access tier, who agreed to it and when, or "not agreed, page stays on default".
6. Open questions and risks.

**Nothing is presented as done unless it was checked.**
