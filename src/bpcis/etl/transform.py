"""Validation and transformation. Pure Pandas: no database or file access.

Each record ends up in exactly one of: valid, rejected (with reasons) or duplicate.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

KEYS = {
    "branches": ["branch_id"],
    "products": ["product_id"],
    "customers": ["customer_id"],
    "sales": ["sale_id"],
    "expenses": ["expense_id"],
    "inventory": ["branch_id", "product_id", "snapshot_month"],
}
SEGMENTS = {"Retail", "Wholesale", "Corporate"}
# Upper bounds keep absurd values from overflowing database columns.
MAX_MONEY = 100_000_000
MAX_QUANTITY = 100_000


@dataclass
class CleanResult:
    valid: pd.DataFrame
    rejected: pd.DataFrame  # original text columns plus `record_key` and `reason`
    duplicates: int = 0
    filled: int = 0


class _Checker:
    """Collects every reason a row is invalid."""

    def __init__(self, index: pd.Index):
        self.reasons = pd.Series("", index=index, dtype=object)

    def reject(self, mask: pd.Series, reason: str) -> None:
        mask = mask.fillna(True).astype(bool)
        self.reasons.loc[mask] = self.reasons.loc[mask] + reason + "; "


def _strip(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        out[col] = out[col].astype("string").str.strip().replace("", pd.NA)
    return out


def _dedupe(df: pd.DataFrame, keys: list[str]) -> tuple[pd.DataFrame, int]:
    """Keep the latest version of each key. Rows with a blank key are left for validation."""
    has_key = df[keys].notna().all(axis=1)
    dup = has_key & df.duplicated(subset=keys, keep="last")
    return df[~dup].copy(), int(dup.sum())


def _number(df, col, check, *, minimum=None, maximum=MAX_MONEY, integer=False, strict=False):
    values = pd.to_numeric(df[col], errors="coerce").astype("float64")
    check.reject(values.isna() | np.isinf(values), f"{col} missing or not a number")
    present = values.notna()
    if minimum is not None:
        too_low = values <= minimum if strict else values < minimum
        check.reject(present & too_low, f"{col} must be {'greater than' if strict else 'at least'} {minimum}")
    check.reject(present & (values > maximum), f"{col} above {maximum}")
    if integer:
        check.reject(present & (values % 1 != 0), f"{col} must be a whole number")
    return values


def _date(df, col, check, *, required=True):
    values = pd.to_datetime(df[col], format="%Y-%m-%d", errors="coerce")
    check.reject(df[col].notna() & values.isna(), f"{col} is not a YYYY-MM-DD date")
    if required:
        check.reject(df[col].isna(), f"{col} is missing")
    return values


def _required(df, cols, check):
    for col in cols:
        check.reject(df[col].isna(), f"{col} is missing")


def _fill(df, col, value) -> int:
    missing = df[col].isna()
    if isinstance(value, pd.Series):
        value = value[missing].astype("string")
        count = int(value.notna().sum())
    else:
        count = int(missing.sum())
    df.loc[missing, col] = value
    return count


def _finish(raw, typed, check, keys, duplicates, filled) -> CleanResult:
    bad = check.reasons != ""
    rejected = raw[bad].copy()
    rejected["record_key"] = rejected[keys].fillna("?").astype(str).agg("|".join, axis=1) if bad.any() else []
    rejected["reason"] = check.reasons[bad].str.rstrip("; ")
    return CleanResult(typed[~bad].reset_index(drop=True), rejected, duplicates, filled)


def _prepare(df, name):
    data, duplicates = _dedupe(_strip(df), KEYS[name])
    return data, data.copy(), _Checker(data.index), duplicates


def clean_branches(df: pd.DataFrame) -> CleanResult:
    raw, out, check, dups = _prepare(df, "branches")
    _required(out, ["branch_id", "branch_name", "city", "region"], check)
    out["opened_date"] = _date(out, "opened_date", check)
    check.reject(out["branch_name"].notna() & out["branch_name"].duplicated(), "branch_name already used")
    return _finish(raw, out, check, KEYS["branches"], dups, 0)


def clean_products(df: pd.DataFrame) -> CleanResult:
    raw, out, check, dups = _prepare(df, "products")
    _required(out, ["product_id", "product_name"], check)
    filled = _fill(out, "category", "Uncategorised")
    for col in ("unit_price", "unit_cost"):
        out[col] = _number(out, col, check, minimum=0, strict=True)
    return _finish(raw, out, check, KEYS["products"], dups, filled)


def clean_customers(df: pd.DataFrame) -> CleanResult:
    raw, out, check, dups = _prepare(df, "customers")
    _required(out, ["customer_id", "customer_name"], check)
    filled = _fill(out, "city", "Unknown") + _fill(out, "segment", "Retail")
    out["segment"] = out["segment"].str.title()
    check.reject(~out["segment"].isin(SEGMENTS), "unknown segment")
    out["signup_date"] = _date(out, "signup_date", check)
    return _finish(raw, out, check, KEYS["customers"], dups, filled)


def clean_sales(df, branch_ids: set, products: pd.DataFrame, customer_ids: set) -> CleanResult:
    """`products` needs product_id, unit_price and unit_cost."""
    raw, out, check, dups = _prepare(df, "sales")
    _required(out, ["sale_id", "branch_id", "product_id"], check)
    lookup = products.drop_duplicates("product_id").set_index("product_id")

    filled = _fill(out, "discount_pct", "0") + _fill(out, "payment_method", "Unknown")
    filled += _fill(out, "unit_price", out["product_id"].map(lookup["unit_price"]))
    filled += _fill(out, "unit_cost", out["product_id"].map(lookup["unit_cost"]))
    status = pd.Series(np.where(out["payment_date"].notna(), "Paid", "Pending"), index=out.index)
    filled += _fill(out, "payment_status", status)
    out["payment_status"] = out["payment_status"].str.title()

    check.reject(out["branch_id"].notna() & ~out["branch_id"].isin(branch_ids), "unknown branch_id")
    check.reject(out["product_id"].notna() & ~out["product_id"].isin(lookup.index), "unknown product_id")
    check.reject(out["customer_id"].notna() & ~out["customer_id"].isin(customer_ids), "unknown customer_id")

    out["sale_date"] = _date(out, "sale_date", check)
    out["payment_date"] = _date(out, "payment_date", check, required=False)
    out["quantity"] = _number(out, "quantity", check, minimum=0, strict=True, maximum=MAX_QUANTITY, integer=True)
    out["unit_price"] = _number(out, "unit_price", check, minimum=0, strict=True)
    out["unit_cost"] = _number(out, "unit_cost", check, minimum=0, strict=True)
    out["discount_pct"] = _number(out, "discount_pct", check, minimum=0, maximum=90)

    check.reject(~out["payment_status"].isin(["Paid", "Pending"]), "unknown payment_status")
    check.reject((out["payment_status"] == "Paid") != raw["payment_date"].notna(),
                 "payment_status does not match payment_date")
    check.reject(out["payment_date"] < out["sale_date"], "payment_date before sale_date")
    return _finish(raw, out, check, KEYS["sales"], dups, filled)


def clean_expenses(df: pd.DataFrame, branch_ids: set) -> CleanResult:
    raw, out, check, dups = _prepare(df, "expenses")
    _required(out, ["expense_id", "branch_id"], check)
    filled = _fill(out, "category", "Other")
    out["category"] = out["category"].str.title()
    check.reject(out["branch_id"].notna() & ~out["branch_id"].isin(branch_ids), "unknown branch_id")
    out["expense_date"] = _date(out, "expense_date", check)
    out["paid_date"] = _date(out, "paid_date", check, required=False)
    check.reject(out["paid_date"] < out["expense_date"], "paid_date before expense_date")
    out["amount"] = _number(out, "amount", check, minimum=0, strict=True)
    return _finish(raw, out, check, KEYS["expenses"], dups, filled)


def clean_inventory(df: pd.DataFrame, branch_ids: set, product_ids: set) -> CleanResult:
    raw, out, check, dups = _prepare(df, "inventory")
    _required(out, ["branch_id", "product_id"], check)
    check.reject(out["branch_id"].notna() & ~out["branch_id"].isin(branch_ids), "unknown branch_id")
    check.reject(out["product_id"].notna() & ~out["product_id"].isin(product_ids), "unknown product_id")
    out["snapshot_month"] = _date(out, "snapshot_month", check)
    check.reject(out["snapshot_month"].notna() & (out["snapshot_month"].dt.day != 1),
                 "snapshot_month must be the first of a month")
    counts = ["opening_stock", "units_received", "units_sold", "closing_stock"]
    for col in counts:
        out[col] = _number(out, col, check, minimum=0, maximum=10_000_000, integer=True)
    out["unit_cost"] = _number(out, "unit_cost", check, minimum=0, strict=True)
    complete = out[counts].notna().all(axis=1)
    balance = out["opening_stock"] + out["units_received"] - out["units_sold"]
    check.reject(complete & (balance != out["closing_stock"]),
                 "closing_stock does not equal opening + received - sold")
    return _finish(raw, out, check, KEYS["inventory"], dups, 0)
