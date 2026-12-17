---
name: de-ci-cd
description: Vendor-neutral CI/CD rules for a data repository — one deploy interface per component, path-scoped pipelines, short-lived credentials, permissions as code, deploy order between models and reports, verification after deploy. Triggers — wiring deployment for a job, a service or the BI portal, a failed or misleading pipeline, or a deploy that changed nothing.
---

# de-ci-cd

Git host, runtime and the owner of access grants are in `.claude/de-profile.md`.

## 1. One interface, different internals

Every deployable component has:

- `deploy.sh`, the single source of truth for its deployment;
- a small CI job that calls it, from one shared template.

`deploy.sh` must:

- run without prompts;
- work from any folder: `cd "$(dirname "$0")"`;
- take parameters from environment variables with defaults;
- be safe to run again;
- take secrets from the secret store;
- keep the **full** list of job arguments. A lost argument can turn a job into a dry run that ends green.

## 2. Two tracks

| | Job track | Portal track |
|---|---|---|
| What | one ingest job or service | the whole BI portal |
| Runs when | its own folder changes | portal or report folders change |
| A failure affects | that component | every report |
| Checks | its tests | host tests, container start, all reports |

Keep the path filters separate. Otherwise a portal failure turns an unrelated job's request red, and its
author looks for a bug that is not there. When the portal build starts to depend on a new folder, add it to
the filter, or a real change deploys nothing and looks green.

## 3. Pipeline stages

1. **On a request:** lint, unit tests, compile the models, build and start the container, secret scan.
2. **After the merge by a human:** deploy only what changed.
3. **After the deploy:** check the live revision, the health path and one real request.

## 4. Credentials and permissions

- Prefer short-lived credentials: the CI platform's OIDC token exchanged for a cloud role. If only long-lived
  keys are possible, keep them in the secret store and rotate them.
- The deploy identity can deploy. It cannot read business data and cannot grant access.
- Each job has its own runtime identity with the minimum it needs.
- **Every grant is declared in code.** A grant made by hand is removed by the next apply, and the failure
  comes weeks later. If the team has no such code yet, record each manual grant in one file.
- The agent prepares the change; a human applies it.

## 5. Deploy order

A model and the report that reads it usually ship from two pipelines.

**Rule:** whichever side deploys first must work against the previous version of the other side.

- Adding a column: model first, report second.
- Removing a column: report first, model second.
- If the order cannot be controlled, the report treats the new column as optional and shows "unknown" when it
  is missing, not zero.

## 6. Schedulers

- The CI identity often may deploy a job but not create its schedule. Make that block optional
  (`APPLY_SCHEDULER=1`) and run it once by hand.
- After creating a schedule, read it back, fire it once through the scheduler, and check the job's run. A
  manual run of the job does not test the schedule.

## 7. Verify a deploy

- [ ] The live revision is the new commit
- [ ] The health path answers
- [ ] One real operation works: a query, a page, a run
- [ ] The schedule is enabled
- [ ] The log has no new errors
- [ ] The rollback command is known

## 8. Lessons

**The deploy was green but the old version runs.** The image was not rebuilt. Use the commit hash as the image
tag and compare it after the deploy.

**It works in CI and fails in a terminal.** Shells differ: in zsh `"$JOB:run"` loses characters. Write
`"${JOB}:run"`.

**A script edited on Windows fails on Linux** with `\r: command not found`. Git changed the line endings. Add
`*.sh text eol=lf` to `.gitattributes`.

**A push without an upstream sent nothing.** Compare the local and remote commit before testing the remote
branch.

**A new identity is not usable at once.** Cloud permissions need time to spread. Wait and retry in bootstrap
scripts.

**Package installation from a system mirror hangs.** Put browsers and system packages into a prebuilt image.
