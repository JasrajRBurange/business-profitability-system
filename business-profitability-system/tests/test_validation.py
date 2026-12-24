"""Data validation and transformation tests (no database needed)."""
import pandas as pd
import pytest

from bpcis.etl import transform

PRODUCTS = pd.DataFrame({"product_id": ["P001"], "unit_price": [100.0], "unit_cost": [60.0]})


def sale(**overrides):
    row = {"sale_id": "S1", "sale_date": "2025-01-05", "branch_id": "BR01", "product_id": "P001",
           "customer_id": "C1", "quantity": "2", "unit_price": "100", "unit_cost": "60",
           "discount_pct": "0", "payment_method": "UPI", "payment_status": "Paid",
           "payment_date": "2025-01-05"}
    return row | overrides


def clean(*rows):
    return transform.clean_sales(pd.DataFrame(rows), {"BR01"}, PRODUCTS, {"C1"})


def test_valid_row_is_typed():
    result = clean(sale())
    assert result.rejected.empty
    assert result.valid.loc[0, "quantity"] == 2
    assert result.valid.loc[0, "sale_date"] == pd.Timestamp("2025-01-05")


@pytest.mark.parametrize("overrides, reason", [
    ({"quantity": "-1"}, "quantity must be greater than 0"),
    ({"quantity": "1.5"}, "whole number"),
    ({"quantity": None}, "quantity missing"),
    ({"quantity": "inf"}, "quantity"),
    ({"sale_date": "31/01/2025"}, "not a YYYY-MM-DD"),
    ({"branch_id": "BR99"}, "unknown branch_id"),
    ({"product_id": "P999"}, "unknown product_id"),
    ({"customer_id": "C999"}, "unknown customer_id"),
    ({"discount_pct": "95"}, "discount_pct above 90"),
    ({"payment_date": "2025-01-01"}, "payment_date before sale_date"),
    ({"payment_status": "Pending"}, "does not match"),
])
def test_invalid_rows_are_rejected_with_reason(overrides, reason):
    result = clean(sale(**overrides))
    assert result.valid.empty
    assert reason in result.rejected["reason"].iloc[0]


def test_missing_values_are_filled():
    result = clean(sale(unit_price="", discount_pct=None, customer_id=None, payment_method=" "))
    row = result.valid.iloc[0]
    assert row["unit_price"] == 100
    assert row["discount_pct"] == 0
    assert row["payment_method"] == "Unknown"
    assert pd.isna(row["customer_id"])  # walk-in customer
    assert result.filled == 3


def test_duplicates_keep_the_latest_version():
    result = clean(sale(quantity="1"), sale(quantity="5"))
    assert result.duplicates == 1
    assert result.valid["quantity"].tolist() == [5]


def test_every_row_is_accounted_for():
    rows = [sale(), sale(), sale(sale_id="S2", quantity="x"), sale(sale_id=None)]
    result = clean(*rows)
    assert len(result.valid) + len(result.rejected) + result.duplicates == len(rows)


def test_inventory_must_balance():
    row = {"branch_id": "BR01", "product_id": "P001", "snapshot_month": "2025-01-01", "opening_stock": "5",
           "units_received": "5", "units_sold": "2", "closing_stock": "99", "unit_cost": "60"}
    result = transform.clean_inventory(pd.DataFrame([row]), {"BR01"}, {"P001"})
    assert "closing_stock does not equal" in result.rejected["reason"].iloc[0]


def test_empty_input_is_handled():
    empty = pd.DataFrame(columns=list(sale()), dtype=str)
    result = transform.clean_sales(empty, {"BR01"}, PRODUCTS, {"C1"})
    assert result.valid.empty and result.rejected.empty
