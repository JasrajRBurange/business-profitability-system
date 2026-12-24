"""All dashboard SQL. Filter values are always passed as query parameters."""
from dataclasses import dataclass
from datetime import date

import pandas as pd

from bpcis.db.connection import read_df


@dataclass(frozen=True)
class Filters:
    start: date
    end: date
    branches: tuple[str, ...] = ()  # empty = all
    products: tuple[str, ...] = ()  # empty = all


def _where(f: Filters, date_expr: str, alias: str, *, by_product: bool = True) -> tuple[str, dict]:
    """Build a WHERE clause. `date_expr` and `alias` are fixed strings from this module."""
    clauses = [f"{date_expr} BETWEEN %(start)s AND %(end)s"]
    params: dict = {"start": f.start, "end": f.end}
    if f.branches:
        clauses.append(f"{alias}.branch_id IN %(branches)s")
        params["branches"] = tuple(f.branches)
    if by_product and f.products:
        clauses.append(f"{alias}.product_id IN %(products)s")
        params["products"] = tuple(f.products)
    return " AND ".join(clauses), params


def _month(column: str) -> str:
    return f"date_trunc('month', {column})::date"


def monthly_sales(f: Filters, settings=None) -> pd.DataFrame:
    where, params = _where(f, "s.sale_date", "s")
    return read_df(f"""
        SELECT {_month('s.sale_date')} AS month, SUM(s.net_revenue) AS revenue,
               SUM(s.cogs) AS cogs, SUM(s.quantity) AS units
        FROM sales s WHERE {where} GROUP BY 1 ORDER BY 1""", params, settings)


def branch_sales(f: Filters, settings=None) -> pd.DataFrame:
    where, params = _where(f, "s.sale_date", "s")
    return read_df(f"""
        SELECT b.branch_id, b.branch_name, SUM(s.net_revenue) AS revenue,
               SUM(s.cogs) AS cogs, SUM(s.quantity) AS units
        FROM sales s JOIN branches b USING (branch_id)
        WHERE {where} GROUP BY b.branch_id, b.branch_name ORDER BY revenue DESC""", params, settings)


def product_sales(f: Filters, settings=None) -> pd.DataFrame:
    where, params = _where(f, "s.sale_date", "s")
    return read_df(f"""
        SELECT p.product_id, p.product_name, p.category, SUM(s.net_revenue) AS revenue,
               SUM(s.cogs) AS cogs, SUM(s.quantity) AS units
        FROM sales s JOIN products p USING (product_id)
        WHERE {where} GROUP BY p.product_id, p.product_name, p.category ORDER BY revenue DESC""",
                   params, settings)


def expenses_by(f: Filters, dimension: str, settings=None) -> pd.DataFrame:
    """Incurred expenses grouped by 'month', 'branch_id' or 'category'."""
    column = {"month": _month("e.expense_date"), "branch_id": "e.branch_id", "category": "e.category"}[dimension]
    where, params = _where(f, "e.expense_date", "e", by_product=False)
    return read_df(f"""
        SELECT {column} AS {dimension}, SUM(e.amount) AS amount
        FROM expenses e WHERE {where} GROUP BY 1 ORDER BY 1""", params, settings)


def monthly_category_expenses(f: Filters, settings=None) -> pd.DataFrame:
    where, params = _where(f, "e.expense_date", "e", by_product=False)
    return read_df(f"""
        SELECT {_month('e.expense_date')} AS month, e.category, SUM(e.amount) AS amount
        FROM expenses e WHERE {where} GROUP BY 1, 2 ORDER BY 1, 2""", params, settings)


def cash_inflows(f: Filters, settings=None) -> pd.DataFrame:
    """Money received, dated by payment date (not sale date)."""
    where, params = _where(f, "s.payment_date", "s")
    return read_df(f"""
        SELECT {_month('s.payment_date')} AS month, SUM(s.net_revenue) AS amount
        FROM sales s WHERE {where} GROUP BY 1 ORDER BY 1""", params, settings)


def cash_expenses(f: Filters, settings=None) -> pd.DataFrame:
    where, params = _where(f, "e.paid_date", "e", by_product=False)
    return read_df(f"""
        SELECT {_month('e.paid_date')} AS month, SUM(e.amount) AS amount
        FROM expenses e WHERE {where} GROUP BY 1 ORDER BY 1""", params, settings)


def cash_purchases(f: Filters, settings=None) -> pd.DataFrame:
    """Stock purchases, assumed paid on the last day of the month received."""
    paid_on = "(i.snapshot_month + INTERVAL '1 month' - INTERVAL '1 day')::date"
    where, params = _where(f, paid_on, "i")
    return read_df(f"""
        SELECT i.snapshot_month AS month, SUM(i.units_received * i.unit_cost) AS amount
        FROM inventory i WHERE {where} GROUP BY 1 ORDER BY 1""", params, settings)


def receivables(f: Filters, settings=None) -> float:
    """Unpaid value of sales made in the period."""
    where, params = _where(f, "s.sale_date", "s")
    frame = read_df(f"""
        SELECT COALESCE(SUM(s.net_revenue), 0) AS amount
        FROM sales s WHERE s.payment_status = 'Pending' AND {where}""", params, settings)
    return float(frame["amount"].iloc[0])


def inventory_rows(f: Filters, settings=None) -> pd.DataFrame:
    """Snapshots for every month touched by the date range (inventory is monthly)."""
    f = Filters(f.start.replace(day=1), f.end, f.branches, f.products)
    where, params = _where(f, "i.snapshot_month", "i")
    return read_df(f"""
        SELECT i.*, p.product_name, p.category
        FROM inventory i JOIN products p USING (product_id)
        WHERE {where}""", params, settings)


def filter_options(settings=None) -> dict:
    span = read_df("""
        SELECT MIN(d) AS first, MAX(d) AS last FROM (
            SELECT sale_date AS d FROM sales UNION ALL SELECT expense_date FROM expenses) x""",
                   settings=settings)
    return {
        "first": span["first"].iloc[0],
        "last": span["last"].iloc[0],
        "branches": read_df("SELECT branch_id, branch_name FROM branches ORDER BY branch_name", settings=settings),
        "products": read_df("SELECT product_id, product_name FROM products ORDER BY product_name", settings=settings),
    }


def pipeline_runs(limit: int = 100, settings=None) -> pd.DataFrame:
    return read_df("SELECT * FROM pipeline_runs ORDER BY run_id DESC LIMIT %(limit)s", {"limit": limit}, settings)


def rejected_records(run_id: int, settings=None) -> pd.DataFrame:
    return read_df("""
        SELECT dataset, record_key, reason, raw_record::text AS raw_record
        FROM rejected_records WHERE run_id = %(run_id)s ORDER BY rejected_id""", {"run_id": run_id}, settings)


def data_version(settings=None) -> str:
    """Changes after each successful run; used to invalidate the dashboard cache."""
    frame = read_df("SELECT MAX(finished_at)::text AS v FROM pipeline_runs WHERE status = 'SUCCESS'",
                    settings=settings)
    return str(frame["v"].iloc[0])
