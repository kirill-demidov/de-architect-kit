# de-architect: running data tasks with Claude Code

**English** · [Русский](README.ru.md)

A set of instructions for Claude Code that turns "build me a mart" into a controlled process: first a plan, then code, then an independent check of the numbers, and only then publication. It is not tied to a warehouse: BigQuery, Snowflake, Databricks, Redshift, ClickHouse or PostgreSQL are described in one profile file.

## The idea in a minute

An agent writes SQL quickly and confidently, including wrong SQL. So the process rests on four rules:

1. **No code without an approved plan.** The plan holds the metric definitions, the grain of the table, the key, the deduplication rule and the numbers that must match.
2. **The one who built it does not check it.** A separate agent recomputes every number with its own queries. It sees the plan and the report, but not the conversation.
3. **The checker fixes nothing.** It only reports PASS or FAIL with evidence.
4. **A human merges the code and grants access.**

```
task ─► /de-architect ─► plan ─► YOU approve ─► de-build ─► de-validator ─► de-reviewer ─► YOU merge
             ▲                                     ▲            │ FAIL
             │                                     └────────────┘
        de-oncall ◄── an alert or a strange number
```

## Installation

The kit is the same for Mac and PC; only the commands differ. You need:

| | Mac | PC (Windows) |
|---|---|---|
| [Claude Code](https://claude.com/claude-code) | yes | yes |
| Git | yes | [Git for Windows](https://git-scm.com/download/win): it includes Git Bash, which the agents use to run commands |
| Python 3.12 | for the portal and the SQL check | the same; tick "Add python.exe to PATH" during setup |
| Docker | optional, to check the portal | optional, Docker Desktop |

Unpack the archive, open a terminal in the `de-architect-kit` folder, and give the path to your repository with models or services.

**Mac** (Terminal)

```bash
bash install.sh /Users/name/path/to/repository
```

**PC** (PowerShell)

```powershell
.\install.cmd "C:\path\to\repository"
```

On a Mac, Finder hides the `.claude` folder. To show it, press `Cmd + Shift + .`

The script copies files into `.claude/` and does not overwrite yours: if a file with the same name differs, it stops and names it. To replace it anyway, add `--force` on a Mac or `-Force` on a PC.

### Fill in the profile

Open Claude Code in the repository and write:

> Fill in `.claude/de-profile.md`. Look for the answers in the repository first, and ask me for the rest.

The profile is the only place that names your platform, commands, limits, large tables and portal. When you change the warehouse, only this file changes. If your platform is not in `de-warehouse-standards/references/platforms.md`, the end of that file has six questions to answer.

Three fields matter most:

- **Read-only identity** — an account that can only `SELECT`. An agent can break a rule written in an instruction; it cannot break a rule in the database permissions.
- **Large tables** — tables that must not be read without a filter, and the column to filter by.
- **Cap** — the limit on the cost or time of one query.

## Your first task

**1. Describe the task.**

> /de-architect I need a mart of net revenue by store and day, so that managers see every morning where it dropped.

Claude studies the sources and asks questions: what counts as revenue, what the grain is, whether the source resends old data, which number to compare with. Answer carefully: most of the quality is decided here.

**2. Read the plan.** It appears in `plans/<task>/plan.md`. An example of a good plan is `examples/plan.md`. Before you approve, check that:

- [ ] the metric definitions match how the business understands them;
- [ ] it is clear what one row of the table is;
- [ ] every important number has a reference and an acceptable difference;
- [ ] the plan says what happens to late and corrected data;
- [ ] the cost and the way to roll back are stated.

**3. Approve in words:** "The plan is approved, start." The answer "fine, but change X" does not count as approval.

**4. Wait for the check.** `de-validator` returns a table: claim → how it was checked → fact. Look at the UNVERIFIED list separately: these are the things that could not be proved.

**5. Before the merge,** run the full check:

> /de-gate

**6. Merge it yourself.**

## What to say in other cases

| Situation | Request |
|---|---|
| A one-off question | "How many customers made a repeat order in November?" — `de-adhoc-report` takes it |
| A test failed or an alert arrived | "Run the de-oncall agent: …alert text…" |
| Check someone else's report | "Run de-validator on the numbers of report X" |
| Check that the second half of a fix was not forgotten | "Run asymmetry-hunter on main..HEAD" |
| Check that descriptions and comments are true | "Run claims-auditor on this document" |
| Create a portal | "/de-architect I want a BI portal for 10 reports, our team is …" |
| Add a report to the portal | "/de-dashboard-publish" and the description of the report |

A small edit that does not change numbers, such as a typo or a label, does not need the full cycle. If a number, a key, a source or access changes, it goes through a plan.

## The BI portal

A portal is one address for all reports, with one login and one access policy. The rules are in `de-bi-portal`.

**First decide whether you need your own.** If reports are charts over marts and analysts build them, take a ready-made Metabase, Superset, Looker or Power BI. Section 8 of the skill shows how to apply the same rules there. Your own portal pays off when reports need custom logic, when tools and write-ups live next to them, or when an agent writes the reports as code.

**If you need your own,** take `portal-starter/`. It is a small working portal with one live report and one static write-up as examples:

**Mac**

```bash
cp -R portal-starter /path/to/repository/portal
cd /path/to/repository/portal
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python dev_server.py          # http://127.0.0.1:8080
```

**PC** (PowerShell)

```powershell
Copy-Item -Recurse portal-starter C:\path\to\repository\portal
cd C:\path\to\repository\portal
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python dev_server.py          # http://127.0.0.1:8080
```

How a report gets onto the portal:

1. **Description:** which question it answers, for whom, from which mart, who owns it.
2. **Mart.** A report reads a ready table. If there is none, the mart comes first, through `/de-architect`.
3. **Code** and an entry in `registry.json`: the card appears in the catalog by itself.
4. **Access.** A new report is closed to everyone except the narrowest group. The data owner decides who may open it, not the agent.
5. **Check:** tests, a container start, and one number on the page compared with the mart.
6. **Publication** by a human, then a check as two people: one with access and one without.

Before real use, put a login proxy in front of the portal and connect your own group service. `portal-starter/README.md` says exactly what to replace.

## What is inside

| Skill | Purpose |
|---|---|
| `de-architect` | entry point: questions, plan, approval, gates |
| `de-build` | building the approved plan, and documentation |
| `de-validate` | independent check of the numbers |
| `de-review` | check of the code against the standards |
| `de-oncall` | alert triage |
| `de-adhoc-report` | one-off questions, read-only |
| `de-warehouse-standards` | cost, names, layers, history; a translation table for platforms |
| `de-sql-models` | incremental models, tests, alerts; a translation table for dbt, Dataform and SQLMesh |
| `de-python-service` | loaders and services |
| `de-ci-cd` | delivery and deploy order |
| `de-bi-portal` | how the portal works and how to add reports |
| `de-dashboard-publish` | taking a report to publication |
| `de-dashboard-ui` | one look for all reports, with ready CSS and JS |

| Agent | Purpose |
|---|---|
| `de-validator` | recomputes the numbers |
| `de-reviewer` | checks the standards |
| `de-oncall` | investigates an alert |
| `asymmetry-hunter` | looks for a rule applied to only one half |
| `claims-auditor` | compares texts with code and data |

The skills are written in English: the model reads them, and the terms match the code. Claude answers in your language.

To try the kit without installing it, or in another tool, give the model the `SKILL.md` you need and the filled profile as plain text. The agents and `/de-gate` work only in Claude Code. In another tool, open a new chat for the check and pass only the plan and the report.

## Limits

- **The checking agents can run commands.** The instructions forbid them to write, but the real protection is a read-only account. `settings.example.json` has examples of deny rules for Claude Code; copy what you need into your `settings.json`.
- **`sql_guard.py` catches mistakes, not malice.** It refuses everything except one `SELECT`, but it does not see what a called function does.
- **The check does not know the business.** It proves that a number was computed by its definition. Whether the definition is right is your decision.
- **The thresholds in the standards are starting points.** Replace them with your own after the first weeks.
- **Platform syntax changes.** Compare the translation tables with the documentation of your version.

## How to develop it

After every non-trivial mistake, add three lines to the standard: problem → cause → fix. Add only what will help in another task. Details of one process stay in its own description. This is how the kit becomes yours.
