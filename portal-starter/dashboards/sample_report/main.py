"""Orders by store — served under /sample-report."""

from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from portal_host.warehouse import query

STATIC = Path(__file__).parent / "static"
MAX_DAYS = 92

ORDERS_SQL = """
SELECT order_dt, store_name, orders_cnt
FROM mng_orders_daily
WHERE order_dt >= :date_from
  AND order_dt < :date_to
ORDER BY order_dt, store_name
"""

app = FastAPI(title="Orders by store", docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/api/data")
def data(date_from: date = date(2026, 1, 1), date_to: date = date(2026, 1, 15)) -> dict[str, object]:
    """Daily orders. `date_to` is not included."""
    if not timedelta(0) < date_to - date_from <= timedelta(days=MAX_DAYS):
        raise HTTPException(422, f"the period must be 1 to {MAX_DAYS} days")
    rows = query(ORDERS_SQL, {"date_from": date_from.isoformat(), "date_to": date_to.isoformat()})
    return {"rows": rows, "data_as_of": max((row["order_dt"] for row in rows), default=None)}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")
