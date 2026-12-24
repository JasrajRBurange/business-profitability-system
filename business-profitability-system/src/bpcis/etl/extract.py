"""Extraction: read raw CSV files as text, without altering them."""
from pathlib import Path

import pandas as pd

# Load order matters: parents (referenced by foreign keys) come first.
DATASETS = {
    "branches": ["branch_id", "branch_name", "city", "region", "opened_date"],
    "products": ["product_id", "product_name", "category", "unit_price", "unit_cost"],
    "customers": ["customer_id", "customer_name", "email", "city", "segment", "signup_date"],
    "sales": ["sale_id", "sale_date", "branch_id", "product_id", "customer_id", "quantity", "unit_price",
              "unit_cost", "discount_pct", "payment_method", "payment_status", "payment_date"],
    "expenses": ["expense_id", "expense_date", "branch_id", "category", "amount", "description", "paid_date"],
    "inventory": ["branch_id", "product_id", "snapshot_month", "opening_stock", "units_received",
                  "units_sold", "closing_stock", "unit_cost"],
}


class ExtractionError(Exception):
    """A raw file is missing, unreadable or has the wrong columns."""


def extract(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Read every `<dataset>*.csv` file, so new batch files are picked up automatically."""
    frames: dict[str, pd.DataFrame] = {}
    found = 0
    for name, columns in DATASETS.items():
        parts = []
        for path in sorted(raw_dir.glob(f"{name}*.csv")):
            try:
                part = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
            except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
                raise ExtractionError(f"Cannot read {path.name}: {exc}") from exc
            missing = set(columns) - set(part.columns)
            if missing:
                raise ExtractionError(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
            parts.append(part[columns])
            found += 1
        frames[name] = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=columns, dtype=str)
    if not found:
        raise ExtractionError(f"No CSV files found in {raw_dir}. Run scripts/generate_data.py first.")
    return frames
