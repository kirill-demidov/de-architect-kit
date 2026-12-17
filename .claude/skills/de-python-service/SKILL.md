---
name: de-python-service
description: Template and mandatory baseline for a data engineering Python job or service on any runtime — idempotency and dedup contract, source quirks, secrets, alerting rules, runbook shape. Triggers — starting a new ingest job, API loader, scheduled task or small service, documenting an existing one, designing pipeline alerts, or reviewing a service spec.
---

# de-python-service

Runtime, scheduler and secret store are in `.claude/de-profile.md`.

## 1. What a job may do

- A job **extracts and loads**. Business logic lives in SQL models, where it can be tested and read.
- One job, one source, one target. A repeated run gives the same target.
- Configuration comes from environment variables with sane defaults. Secrets come only from the secret
  store; `.env` is for local work and is git-ignored.

## 2. Service card

Fill in before development and keep it next to the code.

| Field | Answer |
|---|---|
| What it does, one sentence | |
| Why; who reads the result | |
| What happens if it fails | nothing / late data / a product degrades |
| Source → target | |
| Key | |
| Repeated run | upsert / period replace / insert only |
| Dedup: where, key, test | |
| Schedule and time zone | |
| Reprocessing window, and the source's own correction rule | |
| Identity and its permissions, with a link to the code that grants them | |
| Secrets (names only) | |
| Alerts go to | |

## 3. Loading rules

- **Unique staging names per run,** with an expiry. Two parallel runs must not collide.
- **Replace a period atomically:** load to staging, check, then swap or write in one transaction.
- **A source that corrects the past is mirrored by window.** An upsert never sees a row the API stopped
  returning. Make the table equal to the API inside the window: upsert what came, delete what did not. The
  window comes from the vendor's correction rule, not from the schedule. Guard the delete: an empty or
  partial answer must not clear the window.
- **Check before writing.** Required fields present, row count plausible, file not stale.
- **An error can arrive inside an HTTP 200.** Check the body's own status before trusting an empty list.
- **Retry only what can succeed:** 429, 5xx, timeouts, with growing pauses and a limit. Stop a batch on the
  first permanent error, such as bad credentials.
- **Name the encoding when opening a text file:** `open(path, encoding="utf-8")`. The default differs on Windows.
- **Every network client has a timeout.** Some libraries wait forever by default.
- **An export window sits inside the refresh window.** Otherwise the oldest exported day can no longer be
  corrected.
- **Freshness of a window is its oldest load time,** not the newest. One manual re-run of a single day makes
  the newest look fine.
- **Sending data to a third party can be irreversible.** Use a dry run by default, a sent log with a unique
  key, a kill switch, and explicit approval for a backfill.

## 4. Alerts people keep reading

1. **Deduplicate by the breakage, not by the run.** The key is a hash of stable facts: pipeline plus the
   sorted set of failed parts. Never a run id, and never the error text, which changes every time.
2. **First time → message. Repeats → silence,** with rare reminders (24 h, 72 h, 168 h). A changed set of
   failures is a new breakage.
3. **Recovery needs a quiet period.** One success does not close a problem. A source that fails and recovers
   all day otherwise sends more messages than no dedup at all. Say "flapping" once.
4. **Announce recovery only for a problem that was announced.**
5. **Save the state after the message was delivered,** not before.
6. **Process failures before successes,** oldest first, and count only events newer than the last one seen.
7. **"Failed, no details" is still a failure.** Never let an empty detail list silence it.
8. **Decide who may wake a human.** Keep an explicit list of important pipelines. Send the rest to a quiet
   channel and say that they are unclassified.
9. **A query stopped by its cost cap** is fine for a person exploring and an outage for a scheduled job. Treat
   them differently.
10. **A failed test is one bit.** If the reader must know *which* row failed, publish a view with one row per
    alert and a stable `alert_key`, and let a small job send the message.
11. **Watch for silence.** Something outside the scheduler must notice that a run never started.

## 5. Runbook

Next to the code: purpose, objects, schedule, how to run locally, how to run one day, how to backfill, how to
stop it, where the logs are, known failures, permissions, cost, change log.

If a deploy needs a paused schedule, "resume and check that it is enabled" is the last explicit step of the
checklist.

## 6. Done

- [ ] Run twice, same target
- [ ] Failure in the middle leaves the old data intact
- [ ] Empty source, partial source and duplicate rows are tested
- [ ] Timeouts and retries are set
- [ ] The alert was seen once on a forced failure
- [ ] Permissions are declared in code, not granted by hand
- [ ] Service card and runbook are written
