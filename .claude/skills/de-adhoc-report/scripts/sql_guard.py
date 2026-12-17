#!/usr/bin/env python3
"""Refuse a SQL file that is not one plain read. Runs no query and knows no vendor.

    sql_guard.py query.sql [--require-filter table:column ...]
    sql_guard.py --selftest

Exit code: 0 = accepted, 1 = wrong usage, 6 = refused.

Dialects disagree on what starts a comment or a string, so the text is read in several ways and is
refused if any valid reading looks unsafe. When in doubt the guard refuses. It is a safety net
against mistakes; the real control is a database identity that can only SELECT.
"""

from __future__ import annotations

import argparse
import itertools
import re
import sys
from pathlib import Path

FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|INTO|TRUNCATE|CREATE|DROP|ALTER|GRANT|REVOKE|CALL|COPY|UNLOAD"
    r"|EXECUTE)\b",
    re.I,
)
STAR = re.compile(
    r"(\bSELECT\s+(DISTINCT\s+|ALL\s+)?|,\s*)(\w+\s*\.\s*)*\*(?!\s*(EXCEPT|EXCLUDE|REPLACE)\b)", re.I
)


def strip(text: str, hash_comments: bool, triple_quotes: bool) -> str | None:
    """Blank out comments and quoted text. None = not valid SQL under this reading."""
    out: list[str] = []
    i = 0
    while i < len(text):
        char = text[i]
        if text.startswith("--", i) or (hash_comments and char == "#"):
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
            out.append(" ")
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                return None
            i = end + 2
            out.append(" ")
        elif char in "'\"`":
            quote = char * 3 if triple_quotes and char != "`" and text.startswith(char * 3, i) else char
            i += len(quote)
            while True:
                end = text.find(quote, i)
                if end < 0:
                    return None
                i = end + len(quote)
                if len(quote) == 1 and text.startswith(quote, i):
                    i += 1  # doubled quote inside the literal
                    continue
                break
            out.append(" q ")
        else:
            out.append(char)
            i += 1
    return "".join(out)


def check(text: str, filters: list[tuple[str, str]] = []) -> str | None:
    """Return the reason for refusal, or None."""
    if re.search(r"""\\['"`]""", text):
        return "a backslash before a quote is read differently by each dialect; double the quote instead"
    if re.search(r"\$\w*\$", text):
        return "dollar-quoted text is not supported"
    if "/*!" in text or re.search(r"/\*(?:(?!\*/).)*/\*", text, re.S):
        return "nested or executable comments are not supported"

    readings = [strip(text, *mode) for mode in itertools.product((False, True), repeat=2)]
    valid = [r.strip().rstrip(";").strip() for r in readings if r is not None]
    if not valid:
        return "a quote or a comment is not closed"
    for sql in valid:
        if ";" in sql:
            return "more than one statement"
        if not re.match(r"[(\s]*(SELECT|WITH)\b", sql, re.I):
            return "the statement must start with SELECT or WITH"
        if found := FORBIDDEN.search(sql):
            return f"{found.group(1).upper()} is not a read"
        if STAR.search(sql):
            return "SELECT *: name the columns"

    for table, column in filters:
        if re.search(rf"\b{re.escape(table)}\b", text, re.I):
            for sql in valid:
                where = re.split(r"\bWHERE\b", sql, flags=re.I)[1:]
                if not any(re.search(rf"\b{re.escape(column)}\b", part, re.I) for part in where):
                    return f"{table} is read without a filter on {column}"
    return None


def selftest() -> int:
    events = [("events", "event_dt")]
    accepted = [
        ("SELECT a FROM t", []),
        ("-- note\nWITH x AS (SELECT a FROM t) SELECT a FROM x;", []),
        ("SELECT COUNT(*) AS cnt, 2 * a AS b FROM t", []),
        ("SELECT * EXCEPT (a) FROM t", []),
        ("SELECT 'it''s; DROP TABLE x' AS s FROM t", []),
        ('SELECT "update" FROM t', []),
        ("SELECT updated_ts, is_deleted FROM t", []),
        ("SELECT a FROM events WHERE event_dt >= DATE '2026-01-01'", events),
        ("SELECT a FROM `p.d.events` WHERE event_dt = DATE '2026-01-01'", events),
        ("SELECT a FROM other", events),
    ]
    refused = [
        ("", []),
        ("DROP TABLE t", []),
        ("SELECT a FROM t; DROP TABLE t", []),
        ("SELECT '--' AS a; DROP TABLE t", []),
        ("WITH d AS (DELETE FROM t RETURNING a) SELECT a FROM d", []),
        ("SELECT a INTO new_table FROM t", []),
        ("SELECT * FROM t", []),
        ("SELECT a, t.* FROM t", []),
        ("SELECT DISTINCT * FROM t", []),
        ("SELECT '\\'; DROP TABLE t; --'", []),
        ("SELECT 1 # '\n; DROP TABLE t; # '", []),
        ("SELECT 1 #1; DROP TABLE t", []),
        ("SELECT '''' ; DROP TABLE t; --'''", []),
        ("SELECT $$'$$; DROP TABLE t; --'", []),
        ("SELECT 1 /* /* */ ' */; DROP TABLE t; --'", []),
        ("SELECT 'open", []),
        ("SELECT a FROM events", events),
        ("SELECT event_dt FROM events WHERE a = 1", events),
        ("SELECT a FROM events WHERE a = 'event_dt'", events),
        ("SELECT a FROM events WHERE a = 1 -- event_dt", events),
    ]
    failures = [f"should be accepted: {q!r} ({check(q, f)})" for q, f in accepted if check(q, f)]
    failures += [f"should be refused: {q!r}" for q, f in refused if not check(q, f)]
    print("\n".join(failures) or f"ok: {len(accepted) + len(refused)} cases")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Refuse a SQL file that is not one plain read.")
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--require-filter", action="append", default=[], metavar="TABLE:COLUMN")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if args.file is None or not args.file.is_file():
        print("usage: sql_guard.py query.sql [--require-filter table:column ...]", file=sys.stderr)
        return 1
    filters = []
    for item in args.require_filter:
        table, separator, column = item.partition(":")
        if not (table and separator and column):
            print(f"wrong --require-filter: {item!r}, expected table:column", file=sys.stderr)
            return 1
        filters.append((table, column))
    if reason := check(args.file.read_text(encoding="utf-8"), filters):
        print(f"REFUSED: {reason}", file=sys.stderr)
        return 6
    print("OK: one read-only statement")
    return 0


if __name__ == "__main__":
    sys.exit(main())
