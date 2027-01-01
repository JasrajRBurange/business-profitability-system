import math

import pandas as pd
import pytest

from bpcis.business import calculations as calc


def test_profit_summary():
    result = calc.profit_summary(1000, 600, 150)
    assert result["gross_profit"] == 400
    assert result["net_profit"] == 250
    assert result["net_margin"] == 0.25


def test_profit_is_unknown_without_attributable_expenses():
    assert calc.profit_summary(1000, 600, None)["net_profit"] is None


def test_zero_revenue_does_not_crash():
    assert math.isnan(calc.profit_summary(0, 0, 10)["net_margin"])


def test_cash_flow_handles_months_with_no_activity_on_one_side():
    inflow = pd.DataFrame({"month": ["2025-02"], "amount": [500.0]})
    purchases = pd.DataFrame({"month": ["2025-01"], "amount": [200.0]})
    expenses = pd.DataFrame({"month": ["2025-02"], "amount": [100.0]})
    result = calc.cash_flow_table(inflow, purchases, expenses)
    assert result["net_cash_flow"].tolist() == [-200, 400]
    assert result["cumulative_cash_flow"].tolist() == [-200, 200]


def test_inventory_turnover():
    rows = pd.DataFrame([{
        "product_id": "P1", "product_name": "Widget", "category": "X", "branch_id": "BR01",
        "snapshot_month": pd.Timestamp(month), "opening_stock": 10, "units_received": 10,
        "units_sold": 10, "closing_stock": 10, "unit_cost": 5.0,
    } for month in ("2025-01-01", "2025-02-01")])
    result = calc.inventory_metrics(rows).iloc[0]
    assert result["cogs"] == 100
    assert result["average_inventory"] == 50
    assert result["turnover"] == 2
    assert result["annual_turnover"] == pytest.approx(12)
    assert result["current_stock"] == 10
