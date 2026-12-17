---
name: de-bi-portal
description: Build a unified BI portal and onboard reports onto it — one host with shared login, a registry that renders the catalog, deny-by-default access tiers, live reports and static write-ups, local checks, delivery and post-deploy verification. Also maps the same rules to Metabase, Superset, Looker or Power BI. Triggers — creating a BI portal, adding or moving a report, a report that opens for the wrong people or for nobody, a broken mount, or a permission error from the warehouse inside a report.
---

# de-bi-portal

Section 7 of `.claude/de-profile.md` says which portal this is. Read it first.

- **Own portal** → this whole skill. A working minimal host is in the kit's `portal-starter/`.
- **Ready-made BI tool** → sections 1, 2, 6 and 8.
- **Nothing yet** → section 1, then decide in `de-architect`.

## 1. What a portal is for

One address where people find every report, log in once, and see only what they may see.

| Job | Why it matters |
|---|---|
| One catalog | nobody asks "where is that dashboard" |
| One login | no report invents its own |
| One access policy | money and personal data are closed by default |
| One look | the same language, theme and tooltip everywhere |
| One owner per report | a wrong number has an address |

**Build or buy.** A ready-made tool is the right default when reports are charts over marts and analysts build
them. An own portal pays off when reports need custom interaction, when static write-ups and tools must live
next to dashboards, or when agents write the reports as code. Both can coexist: an own catalog can link to
reports in a BI tool.

## 2. The report spec

Complete before any work. Anything missing → stop and list it. **Never invent a source or a metric.**

| Field | Example |
|---|---|
| Slug, kebab-case | `net-revenue` |
| Question it answers, and for whom | "Which stores lost revenue this week?" for store managers |
| Source table | `analytics.mart.mng_revenue_daily` |
| Metrics, slices, default period | net revenue by store, last 30 days |
| Type | live report / static write-up / link |
| Access tier, agreed with the data owner | `tier-money` |
| Freshness the page must show | daily, by 09:00 UTC |
| Owner | a person |

A report reads a mart. If the page needs joins over raw data, the mart comes first, through `de-architect`.

## 3. Architecture of an own portal

```
browser ─► authentication proxy ─► portal host (one process)
                                     ├─ /              catalog, rendered from the registry
                                     ├─ /api/me        who am I, logout address
                                     ├─ /api/registry  cards this person may open
                                     ├─ /healthz       open health check
                                     ├─ /assets        shared styles and scripts
                                     ├─ /<slug>        live report (mounted application)
                                     └─ /reports/<slug>/  static write-up
```

**Authentication is outside the reports.** A proxy logs the user in and passes a **signed** token: Google IAP,
Cloudflare Access, oauth2-proxy, an AWS load balancer, Microsoft Entra. The host verifies the signature, the
audience and the issuer on every request. Never trust a plain e-mail header: anyone who reaches the host
directly can write it.

**Access is decided once, in the host.** One policy file maps a path to groups. The longest matching path wins.
A path without a line falls to `default`, which is the narrowest group. If the group service is down, the host
answers 503 and does not open the page.

**Data is read by the portal's identity,** not by the viewer's. This is simple and cacheable, and it means that
the portal's policy is the only thing between a viewer and the data. When rows must differ per viewer, filter on
the server by the verified e-mail, never in the browser.

**One process is shared fate.** One failed import or one changed library version can take down every report. So:
lazy clients, pinned libraries, a container start test on every request.

**One registry.** The catalog, the mounts and the access check all read one file. Then a route cannot exist
without a card, and the test suite can compare them.

### Files in the starter

```
portal/
├── registry.json          every report: slug, title, type, category, owner, module
├── access_policies.yaml   path → groups, `default` is the narrowest
├── groups.yaml            demo membership; replace with your directory service
├── portal_host/           app, auth, access, registry, warehouse
├── dashboards/<name>/     live reports
├── reports/<slug>/        static write-ups
├── public/                home page and shared assets
├── tests/
└── dev_server.py          local run with a fake user, never shipped
```

## 4. Add a live report — in this order

1. **Branch** from a fresh main. Check `git branch --show-current` before every commit.
2. **Scaffold** `dashboards/<name>/`: `__init__.py`, `main.py` with `app`, `static/index.html`. The folder uses
   `snake_case`, the slug uses `kebab-case`.
3. **Follow the page rules:**
   - Links to your own files and API are **relative**: `./api/data`, not `/api/data`. The report lives under
     `/<slug>`, so an absolute path goes to the host. The exceptions are the host's own `/assets/...` and
     `/api/me`.
   - Warehouse clients are created on first use, never at import.
   - No login, logout or identity code in the report.
   - SQL has explicit columns, a pruning filter, bound parameters and a cap. Never build SQL from user input.
   - The page has four states: loading, data, empty, error. It shows the period and the data freshness.
   - The interface follows `de-dashboard-ui`.
4. **Cache** by every input that changes the rows: filters, grouping, and the viewer if rows depend on the viewer.
   Copy a cached object before changing it.
5. **Register** it in `registry.json` (section 5).
6. **Set access** in `access_policies.yaml` (section 6).
7. **Libraries:** add only what is missing, pinned. Do not change an existing version without checking every
   report.
8. **Verify** (section 7).
9. **Deliver:** a request with the spec, the checks and the access decision. A human merges.
10. **Grant data access** if the source is new to the portal's identity: a change in the code that owns grants. The
    agent prepares it, a human applies it. Until then the page opens and the query fails with a permission error.
11. **After the deploy:** open the page as a person from the tier and as a person outside it. Compare one number
    with the mart.

### A static write-up

A self-contained page without a server: put it in `reports/<slug>/index.html` and add a registry entry. It inherits
the `/reports` policy. Add its own line only when one write-up must be narrower or wider. The numbers are frozen, so
the page states the date and the period, and includes or links its SQL.

### A link to another tool

A registry entry with `type: external` and a full `url`. Access is controlled by the other tool; say so in the
description.

## 5. The registry entry

| Field | Rule |
|---|---|
| `slug` | unique, kebab-case, permanent |
| `title` | the words a reader would search for |
| `type` | `dashboard`, `tool`, `report`, `ab_test`, `external` |
| `category` | one from the fixed list |
| `description` | what question it answers; up to 400 characters |
| `tags` | synonyms that are not in the title |
| `author` | the current owner |
| `added_dt` | set once, never moved |
| `module` | for live reports: the Python module with `app` |
| `url` | for external links |
| `ab_verdict` | for `ab_test`: `adopt`, `keep_baseline`, `no_difference` |
| `archived_dt` | optional: the entry leaves the main list and stays searchable |

Archive instead of deleting: old links keep working.

## 6. Access

**Ask the data owner; do not choose alone.** A green pipeline cannot tell you that the tier is wrong. Record the
answer in the request.

| Tier | Typical content |
|---|---|
| product | usage metrics, pipeline health |
| money | revenue, costs, invoices |
| personal | names, contacts, single-customer pages |
| admin (`default`) | tools that change shared state, anything without a decision |

Rules for any portal:

- **Deny by default.** A new page is closed until someone opens it on purpose.
- **Groups, not people.** Membership is managed where the company manages people.
- **Check whether nested groups are expanded.** Many directory APIs return direct members only.
- **A shared mailbox is a person too.** Whoever reads it has the tier.
- **The catalog hides what a person cannot open,** by calling the same function as the access check. A second
  implementation drifts and starts lying.
- **Search text and filters can be sensitive.** Proxies log addresses, so send such input in a request body.
- **Exports obey the same policy** as the page.
- **The warehouse is a separate door.** Closing a page does not close the table.

## 7. Verify before the request

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python dev_server.py            # http://127.0.0.1:8080, fake user, local only
docker build -t bi-portal:local .
```

- [ ] Tests are green: registry, mounts, access, login
- [ ] The container starts. If Docker is unavailable, write **"container check SKIPPED: reason"**, never green
- [ ] Without a token the page answers 401; with the wrong group, 403
- [ ] Every data endpoint was called and returned real data
- [ ] One number on the page equals the mart for the same period
- [ ] Both themes and all languages were opened; empty and error states were seen
- [ ] Links are relative, clients are lazy
- [ ] The tier is agreed and written in the request

## 8. The same rules in a ready-made BI tool

| Portal rule | Metabase, Superset, Looker, Power BI |
|---|---|
| Registry entry | title, description, owner and tags on the dashboard; one folder per domain |
| Access tier | groups on folders or workspaces; remove default access for "all users" |
| Report reads a mart | the semantic model or dataset points to `mng_` and `fact_`, not to raw tables |
| Definition in one place | measures live in the semantic layer, not in each chart |
| Portal identity | a service account with read access to marts only |
| Row filters per viewer | the tool's row-level security, tested with a second account |
| Reports as code | exported definitions in git, where the tool supports it |
| Archive | a separate read-only folder, not deletion |

The gates do not change: spec, plan, independent check of the numbers, review, human publication.

## 9. Lessons

**A report that names a new column breaks when it deploys first.** See deploy order in `de-ci-cd`.

**A page that *reports* on access should not fail like a gate.** The gate closes on an error. A read-only report
shows the last good data and its age.

**A test fixture that states the premise tests the premise.** Check the shape of a directory or warehouse answer
against the real one once, before you build a fixture from it.

**Prefix rules need a nested example in tests.** `/reports` together with `/reports/secret` proves that the longest
path wins; flat examples pass even when the rule is inverted.

**Path tricks bypass prefix rules.** `/reports/open/../secret/` can match the open rule and serve the closed file.
Reject such paths before the access check.

**Do not index a hand-made copy of documents for search.** It drifts from its source within days. Good titles,
descriptions and tags find more than a stale full-text index.

**`localStorage` is shared by the whole address.** Two pages of one portal must not reuse one key for different data.
