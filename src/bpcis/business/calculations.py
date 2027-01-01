"""Business rules as pure functions (easy to test, no database)."""
import numpy as np
import pandas as pd


def safe_divide(numerator, denominator):
    """Division that returns NaN instead of failing on a zero denominator."""
    num = np.asarray(numerator, dtype="float64")
    den = np.asarray(denominator, dtype="float64")
    result = np.divide(num, den, out=np.full(np.broadcast(num, den).shape, np.nan), where=den != 0)
    return float(result) if result.ndim == 0 else result


def profit_summary(revenue: float, cogs: float, operating_expenses: float | None) -> dict:
    """Gross and net profit. Pass None when expenses cannot be attributed (product filter)."""
    gross = revenue - cogs
    net = None if operating_expenses is None else gross - operating_expenses
    return {
        "revenue": revenue,
        "cogs": cogs,
        "gross_profit": gross,
        "gross_margin": safe_divide(gross, revenue),
        "operating_expenses": operating_expenses,
        "net_profit": net,
        "net_margin": None if net is None else safe_divide(net, revenue),
    }


def profit_table(sales: pd.DataFrame, expenses: pd.DataFrame | None, on: str) -> pd.DataFrame:
    """Combine sales (revenue, cogs) with expenses (amount) on a month or branch column."""
    out = sales.copy()
    if expenses is not None:
        out = out.merge(expenses[[on, "amount"]], on=on, how="outer")
        out = out.rename(columns={"amount": "expenses"})
        numeric = [c for c in ("revenue", "cogs", "units", "expenses") if c in out.columns]
        out[numeric] = out[numeric].astype(float).fillna(0)
    out["gross_profit"] = out["revenue"] - out["cogs"]
    out["gross_margin"] = safe_divide(out["gross_profit"], out["revenue"])
    if expenses is not None:
        out["net_profit"] = out["gross_profit"] - out["expenses"]
        out["net_margin"] = safe_divide(out["net_profit"], out["revenue"])
    return out


def cash_flow_table(inflows: pd.DataFrame, purchases: pd.DataFrame, expenses_paid: pd.DataFrame | None) -> pd.DataFrame:
    """Monthly cash flow. Each input has `month` and `amount`."""
    parts = {"inflow": inflows, "purchases_paid": purchases, "expenses_paid": expenses_paid}
    series = {
        name: (frame.set_index("month")["amount"] if frame is not None and not frame.empty
               else pd.Series(dtype="float64"))
        for name, frame in parts.items()
    }
    out = pd.DataFrame(series).astype(float).fillna(0).sort_index()
    out["outflow"] = out["purchases_paid"] + out["expenses_paid"]
    out["net_cash_flow"] = out["inflow"] - out["outflow"]
    out["cumulative_cash_flow"] = out["net_cash_flow"].cumsum()
    return out.rename_axis("month").reset_index()


def inventory_metrics(rows: pd.DataFrame, fast_share: float = 0.2, slow_share: float = 0.2) -> pd.DataFrame:
    """Per-product stock and turnover from monthly branch/product snapshots.

    turnover  = cost of units sold / average inventory value (for the period)
    annualised = turnover * 12 / months covered
    """
    columns = ["product_id", "product_name", "category", "units_sold", "current_stock", "stock_value",
               "cogs", "average_inventory", "turnover", "annual_turnover", "days_of_cover", "movement"]
    if rows.empty:
        return pd.DataFrame(columns=columns)
    data = rows.copy()
    data["cogs"] = data["units_sold"] * data["unit_cost"]
    data["avg_value"] = (data["opening_stock"] + data["closing_stock"]) / 2 * data["unit_cost"]
    months = data["snapshot_month"].nunique()
    keys = ["product_id", "product_name", "category"]

    # Sum across branches within each month, then average across months.
    monthly = data.groupby(keys + ["snapshot_month"], as_index=False)[["units_sold", "cogs", "avg_value"]].sum()
    out = monthly.groupby(keys, as_index=False).agg(units_sold=("units_sold", "sum"), cogs=("cogs", "sum"))
    out = out.merge(
        (monthly.groupby("product_id")["avg_value"].sum() / months).rename("average_inventory"),
        on="product_id",
    )
    latest = data[data["snapshot_month"] == data["snapshot_month"].max()].copy()
    latest["value"] = latest["closing_stock"] * latest["unit_cost"]
    current = latest.groupby("product_id").agg(current_stock=("closing_stock", "sum"), stock_value=("value", "sum"))
    out = out.merge(current, on="product_id", how="left").fillna({"current_stock": 0, "stock_value": 0})

    out["turnover"] = safe_divide(out["cogs"], out["average_inventory"])
    out["annual_turnover"] = out["turnover"] * 12 / months
    days = months * 365 / 12
    out["days_of_cover"] = safe_divide(out["current_stock"] * days, out["units_sold"])

    rank = out["annual_turnover"].fillna(0).rank(pct=True, method="first")
    out["movement"] = np.select([rank > 1 - fast_share, rank <= slow_share], ["Fast", "Slow"], default="Normal")
    return out[columns].sort_values("annual_turnover", ascending=False).reset_index(drop=True)
