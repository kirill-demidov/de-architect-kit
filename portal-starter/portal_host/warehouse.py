"""The only place that knows the warehouse. Reports call `query`.

The demo uses an in-memory SQLite database. To connect a real warehouse, replace `_connect` with your
driver (google-cloud-bigquery, snowflake-connector-python, databricks-sql-connector, redshift-connector,
clickhouse-connect, psycopg) and adjust parameter style. Keep four properties:

1. the client is created on first use, never at import;
2. the identity can only SELECT, and only from marts;
3. every query has a cost or time cap and a timeout;
4. values are bound as parameters, never formatted into the SQL text.
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Mapping
from functools import lru_cache
from typing import Any

_lock = threading.Lock()


@lru_cache(maxsize=1)
def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("CREATE TABLE mng_orders_daily (order_dt TEXT, store_name TEXT, orders_cnt INTEGER)")
    connection.executemany(
        "INSERT INTO mng_orders_daily VALUES (?, ?, ?)",
        [
            (f"2026-01-{day:02d}", store, base + day * step)
            for store, base, step in (("North", 120, 3), ("South", 90, 5), ("Online", 200, -2))
            for day in range(1, 15)
        ],
    )
    connection.execute("PRAGMA query_only = ON")
    return connection


def query(sql: str, parameters: Mapping[str, Any]) -> list[dict[str, Any]]:
    with _lock:
        return [dict(row) for row in _connect().execute(sql, parameters)]
