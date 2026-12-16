"""Lab 3c: the analytics agent's tools."""
from __future__ import annotations

import sqlite3
import time  # noqa: F401
import uuid  # noqa: F401

from google.adk.tools import ToolContext
from google.genai import types  # noqa: F401

from dukkan import config
from dukkan.analytics.sandbox import run_chart_code  # noqa: F401
from dukkan.analytics.sql_guard import QueryRejected, check_query  # noqa: F401


def _read_only_connection() -> sqlite3.Connection:
    # mode=ro: SQLite itself refuses any write, whatever the SQL says.
    return sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True)


def run_sql(query: str) -> dict:
    """Run one read-only SQL SELECT on the Dukkan store database (SQLite) and return the rows.

    Use only the tables and columns in the schema. Write SQLite syntax; dates are 'YYYY-MM-DD' text.
    A LIMIT is added if the query has none. Returns {"sql", "columns", "rows", "row_count"},
    or {"error", "sql"} if the query was rejected or failed: then fix the SQL and try again.
    """
    try:
        sql = check_query(query)
    except QueryRejected as e:
        return {"error": f"query rejected: {e}", "sql": query}
    con = _read_only_connection()
    try:
        deadline = time.monotonic() + config.SQL_TIMEOUT_SECONDS
        con.set_progress_handler(lambda: int(time.monotonic() > deadline), 10_000)
        cur = con.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = [list(r) for r in cur.fetchall()]
        return {"sql": sql, "columns": columns, "rows": rows, "row_count": len(rows)}
    except sqlite3.OperationalError as e:
        return {"error": str(e), "sql": sql}
    finally:
        con.close()

def check_delivery_dates() -> dict:
    """Data-quality check: deliveries dated before their order was placed."""
    sql = (
        "SELECT d.order_id, o.placed_date, d.delivered_date "
        "FROM deliveries d JOIN orders o ON o.order_id = d.order_id "
        "WHERE date(d.delivered_date) < date(o.placed_date)"
    )
    result = run_sql(sql)
    if "error" in result:
        return result
    return {"count": result["row_count"], "rows": result["rows"], "sql": result["sql"]}
CHART_CODE = {
    "bar": "xs=[str(r[0]) for r in data]; ys=[r[1] for r in data]\nfig, ax = plt.subplots(figsize=(7,4)); ax.bar(xs, ys, color='#4A4D4E')\nax.spines[['top','right']].set_visible(False); plt.xticks(rotation=20, ha='right')",
    "barh": "xs=[str(r[0]) for r in data]; ys=[r[1] for r in data]\nfig, ax = plt.subplots(figsize=(7,4)); ax.barh(xs, ys, color='#4A4D4E')\nax.spines[['top','right']].set_visible(False)",
    "line": "xs=[str(r[0]) for r in data]; ys=[r[1] for r in data]\nfig, ax = plt.subplots(figsize=(7,4)); ax.plot(xs, ys, marker='o', color='#E60000')\nax.spines[['top','right']].set_visible(False); plt.xticks(rotation=20, ha='right')",
    "pie": "xs=[str(r[0]) for r in data]; ys=[r[1] for r in data]\nfig, ax = plt.subplots(figsize=(5,5)); ax.pie(ys, labels=xs, autopct='%1.0f%%')",
}


async def make_chart(data: list, kind: str, title: str, tool_context: ToolContext = None) -> dict:
    """Draw a chart from query results and save it as an image.

    data: rows of [label, value] pairs, e.g. [["NileExpress", 3.2], ["Sahm Delivery", 2.8]].
    kind: bar, barh, line or pie.
    title: a short chart title.
    Returns {"chart": path} or {"error": ...}.
    """
    if kind not in CHART_CODE:
        return {"error": f"kind must be one of: {', '.join(CHART_CODE)}"}
    rows = []
    for r in data or []:
        if not isinstance(r, (list, tuple)) or len(r) < 2 or isinstance(r[1], bool) or not isinstance(r[1], (int, float)):
            return {"error": "data must be rows of [label, number]"}
        rows.append([str(r[0]), r[1]])
    if not rows:
        return {"error": "no data to chart"}
    code = CHART_CODE[kind] + f"\nax.set_title({title!r})"
    result = run_chart_code(code, rows, config.CHART_DIR / f"chart-{uuid.uuid4().hex[:8]}.png")
    if not result["ok"]:
        return {"error": result["error"]}
    if tool_context is not None:
        try:
            png = open(result["path"], "rb").read()
            await tool_context.save_artifact(
                f"chart-{uuid.uuid4().hex[:8]}.png", types.Part.from_bytes(data=png, mime_type="image/png")
            )
        except Exception:
            pass  # the chart file still exists; the artifact is only a bonus
    return {"chart": result["path"]}
