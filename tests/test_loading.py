"""Database loading tests: run the whole pipeline on a tiny dataset."""
from datetime import date

from bpcis.analytics import queries
from bpcis.db.connection import read_df
from bpcis.etl.pipeline import run_pipeline


def count(settings, table):
    return int(read_df(f"SELECT COUNT(*) AS n FROM {table}", settings=settings)["n"].iloc[0])


def test_first_load_and_accounting(test_settings):
    summary = run_pipeline("test", test_settings)
    assert summary["status"] == "SUCCESS"
    assert summary["invalid_records"] == 2
    assert summary["duplicate_records"] == 1
    assert summary["records_extracted"] == (summary["records_processed"]
                                            + summary["invalid_records"] + summary["duplicate_records"])
    assert count(test_settings, "sales") == 2
    assert count(test_settings, "rejected_records") == 2


def test_rerun_creates_no_duplicates(test_settings):
    first = run_pipeline("test", test_settings)
    second = run_pipeline("test", test_settings)
    assert second["records_inserted"] == 0
    assert second["records_updated"] == 0
    assert second["records_unchanged"] == first["records_processed"]
    assert count(test_settings, "sales") == 2


def test_changed_row_is_updated(test_settings):
    run_pipeline("test", test_settings)
    path = test_settings.raw_dir / "expenses.csv"
    path.write_text(path.read_text().replace("Rent,50,", "Rent,75,"))
    summary = run_pipeline("test", test_settings)
    assert (summary["records_inserted"], summary["records_updated"]) == (0, 1)


def test_batch_without_master_files_loads_incrementally(test_settings):
    run_pipeline("test", test_settings)
    for path in test_settings.raw_dir.glob("*.csv"):
        path.unlink()
    (test_settings.raw_dir / "sales_next.csv").write_text(
        "sale_id,sale_date,branch_id,product_id,customer_id,quantity,unit_price,unit_cost,"
        "discount_pct,payment_method,payment_status,payment_date\n"
        "S4,2025-02-01,BR01,P001,C00001,1,,,0,UPI,Paid,2025-02-01\n")
    summary = run_pipeline("test", test_settings)
    assert summary["records_inserted"] == 1
    assert count(test_settings, "sales") == 3


def test_failure_is_recorded_and_nothing_is_loaded(test_settings):
    (test_settings.raw_dir / "sales.csv").write_text("wrong,columns\n1,2\n")
    summary = run_pipeline("test", test_settings)
    assert summary["status"] == "FAILED"
    assert "missing columns" in summary["error_message"]
    assert count(test_settings, "sales") == 0


def test_analytics_against_known_numbers(test_settings):
    run_pipeline("test", test_settings)
    everything = queries.Filters(date(2025, 1, 1), date(2025, 1, 31))
    monthly = queries.monthly_sales(everything, test_settings)
    assert monthly["revenue"].iloc[0] == 380  # 2 x 100 less 10%, plus 200
    assert monthly["cogs"].iloc[0] == 270
    assert queries.cash_inflows(everything, test_settings)["amount"].iloc[0] == 180
    assert queries.receivables(everything, test_settings) == 200
    one_product = queries.Filters(date(2025, 1, 1), date(2025, 1, 31), ("BR01",), ("P001",))
    assert queries.monthly_sales(one_product, test_settings)["revenue"].iloc[0] == 180
