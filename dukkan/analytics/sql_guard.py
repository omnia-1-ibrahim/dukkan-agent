"""Lab 3c: decide whether a query may run. Parse it; never string-match.

A query passes only if it is:
- exactly one statement (no "SELECT ...; DROP ..."),
- a SELECT (optionally with WITH ... or UNION of SELECTs), nothing that writes or changes settings,
- reading only the allowed tables.
A LIMIT is added when the query has none. The read-only connection and the
timeout in tools.py are the second line of defence if this check ever misses something.
"""
from __future__ import annotations

import sqlglot
from sqlglot import exp

from dukkan import config

ALLOWED_TABLES = {"orders", "order_items", "products", "deliveries", "returns"}


class QueryRejected(ValueError):
    pass


def check_query(query: str, limit: int | None = None) -> str:
    """Return the SQL that will run (with a LIMIT), or raise QueryRejected with a reason."""
    limit = limit or config.SQL_ROW_LIMIT
    try:
        statements = [s for s in sqlglot.parse(query, read="sqlite") if s is not None]
    except sqlglot.errors.ParseError as e:
        raise QueryRejected(f"could not parse the query: {e}")
    if len(statements) != 1:
        raise QueryRejected("exactly one statement is allowed")
    stmt = statements[0]
    if not isinstance(stmt, (exp.Select, exp.Union)):
        raise QueryRejected("only SELECT queries are allowed")
    forbidden = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Command, exp.Pragma)
    if any(stmt.find_all(*forbidden)):
        raise QueryRejected("this query contains a statement that changes data or settings")
    cte_names = {c.alias_or_name.lower() for c in stmt.find_all(exp.CTE)}
    tables = {t.name.lower() for t in stmt.find_all(exp.Table)} - cte_names
    bad = tables - ALLOWED_TABLES
    if bad:
        raise QueryRejected(f"table not allowed: {', '.join(sorted(bad))}")
    if not stmt.args.get("limit"):
        stmt = stmt.limit(limit)
    return stmt.sql(dialect="sqlite")
