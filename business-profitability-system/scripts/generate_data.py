"""Generate the synthetic retail datasets (deterministic: same seed, same files).

data/raw/          Jan 2025 - Nov 2026, with deliberate data-quality problems
data/incremental/  Dec 2026, for demonstrating an incremental load
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INCREMENTAL = ROOT / "data" / "incremental"
rng = np.random.default_rng(42)

MONTHS = pd.date_range("2025-01-01", "2026-12-01", freq="MS")  # last one = incremental
CUTOFF = pd.Timestamp("2026-11-30")
EXPENSE_SCALE = 0.62  # calibrates operating costs against gross profit

# id, name, city, region, opened, demand weight, monthly rent
BRANCHES = [
    ("BR01", "Mumbai Central", "Mumbai", "West", "2019-04-01", 1.45, 210000),
    ("BR02", "Pune Camp", "Pune", "West", "2020-07-15", 1.05, 125000),
    ("BR03", "Nagpur Sitabuldi", "Nagpur", "Central", "2021-02-10", 0.75, 85000),
    ("BR04", "Bengaluru Indiranagar", "Bengaluru", "South", "2020-01-20", 1.25, 180000),
    ("BR05", "Delhi Karol Bagh", "Delhi", "North", "2022-09-05", 0.80, 190000),
]

CATALOG = {
    "Electronics": (["Bluetooth Speaker", "Wireless Mouse", "Power Bank", "Earbuds", "Keyboard",
                     "Smart Watch", "Webcam", "USB Hub", "LED Monitor", "Router"], 500, 9000, 0.76),
    "Home & Kitchen": (["Mixer Grinder", "Pressure Cooker", "Water Bottle", "Dinner Set", "Electric Kettle",
                        "Non-stick Pan", "Storage Box", "Table Fan", "Iron", "Induction Cooktop"], 250, 4500, 0.66),
    "Apparel": (["Cotton T-Shirt", "Denim Jeans", "Kurta", "Hoodie", "Formal Shirt",
                 "Track Pants", "Saree", "Jacket", "Socks Pack", "Cap"], 150, 2500, 0.55),
    "Grocery": (["Basmati Rice 5kg", "Sunflower Oil 5L", "Atta 10kg", "Toor Dal 2kg", "Tea 1kg",
                 "Coffee 500g", "Dry Fruit Box", "Honey 500g", "Ghee 1L", "Spice Kit"], 180, 1200, 0.82),
    "Stationery": (["Notebook Pack", "Gel Pen Set", "Desk Organiser", "Art Kit", "Backpack",
                    "Calculator", "Whiteboard", "File Folder Set", "Sticky Notes", "Stapler"], 80, 1500, 0.60),
}
MONTH_FACTOR = {1: .95, 2: .9, 3: 1.0, 4: .95, 5: 1.0, 6: .9, 7: .9, 8: 1.05, 9: 1.1, 10: 1.35, 11: 1.3, 12: 1.15}


def build_masters():
    branches = pd.DataFrame(
        [b[:5] for b in BRANCHES], columns=["branch_id", "branch_name", "city", "region", "opened_date"]
    )
    rows = []
    for category, (names, low, high, cost_ratio) in CATALOG.items():
        for name in names:
            price = float(round(rng.uniform(low, high), -1))
            cost = round(price * (cost_ratio + rng.uniform(-0.05, 0.05)), 2)
            rows.append((f"P{len(rows) + 1:03d}", name, category, price, cost))
    products = pd.DataFrame(rows, columns=["product_id", "product_name", "category", "unit_price", "unit_cost"])

    first = ["Aarav", "Diya", "Kabir", "Ananya", "Vivaan", "Isha", "Rohan", "Meera", "Arjun", "Sara",
             "Neha", "Aditya", "Priya", "Rahul", "Sneha", "Imran", "Gurpreet", "Joseph", "Lakshmi", "Farah"]
    last = ["Sharma", "Patil", "Iyer", "Khan", "Deshmukh", "Reddy", "Gupta", "Nair", "Singh", "Joshi"]
    n = 1500
    names = [f"{rng.choice(first)} {rng.choice(last)}" for _ in range(n)]
    customers = pd.DataFrame({
        "customer_id": [f"C{i:05d}" for i in range(1, n + 1)],
        "customer_name": names,
        "email": [f"{name.lower().replace(' ', '.')}{i}@example.com" for i, name in enumerate(names, 1)],
        "city": rng.choice([b[2] for b in BRANCHES], n),
        "segment": rng.choice(["Retail", "Wholesale", "Corporate"], n, p=[.78, .14, .08]),
        "signup_date": (pd.Timestamp("2022-01-01")
                        + pd.to_timedelta(rng.integers(0, 1090, n), unit="D")).strftime("%Y-%m-%d"),
    })
    return branches, products, customers


def build_sales(products, customers):
    popularity = rng.lognormal(0, 0.9, len(products))
    popularity /= popularity.sum()
    frames = []
    for i, month in enumerate(MONTHS):
        for branch in BRANCHES:
            n = int(360 * branch[5] * MONTH_FACTOR[month.month] * (1 + 0.006 * i) * rng.uniform(.92, 1.08))
            picks = rng.choice(len(products), n, p=popularity)
            chosen = products.iloc[picks].reset_index(drop=True)
            dates = month + pd.to_timedelta(rng.integers(0, month.days_in_month, n), unit="D")
            method = rng.choice(["UPI", "Card", "Cash", "Credit"], n, p=[.45, .25, .18, .12])
            lag = np.where(method == "Credit", rng.integers(10, 61, n), 0)
            frames.append(pd.DataFrame({
                "sale_date": dates, "branch_id": branch[0], "product_id": chosen["product_id"],
                "customer_id": rng.choice(customers["customer_id"], n),
                "quantity": 1 + rng.poisson(1.8, n),
                "unit_price": chosen["unit_price"], "unit_cost": chosen["unit_cost"],
                "discount_pct": rng.choice([0, 5, 10, 15], n, p=[.6, .2, .14, .06]),
                "payment_method": method,
                "payment_date": dates + pd.to_timedelta(lag, unit="D"),
            }))
    sales = pd.concat(frames, ignore_index=True).sort_values("sale_date", kind="stable").reset_index(drop=True)
    sales.insert(0, "sale_id", [f"S{i:07d}" for i in range(1, len(sales) + 1)])
    return sales


def settle(frame: pd.DataFrame, date_col: str, as_of: pd.Timestamp) -> pd.Series:
    """Payments dated after `as_of` have not happened yet."""
    return frame[date_col].where(frame[date_col] <= as_of)


def build_expenses():
    rows = []
    for month in MONTHS:
        for bid, *_, weight, rent in BRANCHES:
            items = {
                "Rent": (rent, 2),
                "Salaries": (330000 * weight ** 0.6, 27),
                "Utilities": (38000 * weight * (1.3 if month.month in (4, 5, 6) else 1), 12),
                "Marketing": (45000 * weight * (2.0 if month.month in (10, 11) else 1), 8),
                "Logistics": (52000 * weight * MONTH_FACTOR[month.month], 18),
                "Maintenance": (16000 * rng.uniform(.3, 2.0), 22),
            }
            for category, (amount, day) in items.items():
                date = month + pd.Timedelta(days=day - 1)
                rows.append({
                    "expense_date": date, "branch_id": bid, "category": category,
                    "amount": round(float(amount * EXPENSE_SCALE * rng.uniform(.93, 1.07)), 2),
                    "description": f"{category} for {month:%b %Y}",
                    "paid_date": date + pd.Timedelta(days=int(rng.integers(0, 15))),
                })
    frame = pd.DataFrame(rows).sort_values("expense_date", kind="stable").reset_index(drop=True)
    frame.insert(0, "expense_id", [f"E{i:06d}" for i in range(1, len(frame) + 1)])
    return frame


def build_inventory(sales, products):
    """Derive monthly stock from sales so the two datasets always reconcile."""
    sold = (sales.assign(snapshot_month=sales["sale_date"].dt.to_period("M").dt.to_timestamp())
            .groupby(["branch_id", "product_id", "snapshot_month"])["quantity"].sum())
    costs = products.set_index("product_id")["unit_cost"]
    rows = []
    for branch in BRANCHES:
        for pid in products["product_id"]:
            series = [int(sold.get((branch[0], pid, m), 0)) for m in MONTHS]
            typical = max(np.mean(series), 4)
            cover = rng.uniform(.3, 1.8)  # months of safety stock; varies turnover
            stock = int(typical * cover) + 2
            for month, units in zip(MONTHS, series):
                target = int(typical * cover * rng.uniform(.8, 1.2))
                received = max(units + target - stock, 0)
                closing = stock + received - units
                rows.append((branch[0], pid, month, stock, received, units, closing, costs[pid]))
                stock = closing
    return pd.DataFrame(rows, columns=["branch_id", "product_id", "snapshot_month", "opening_stock",
                                       "units_received", "units_sold", "closing_stock", "unit_cost"])


def finalise_sales(sales, as_of):
    out = sales.copy()
    out["payment_date"] = settle(out, "payment_date", as_of)
    out["payment_status"] = np.where(out["payment_date"].notna(), "Paid", "Pending")
    cols = ["sale_id", "sale_date", "branch_id", "product_id", "customer_id", "quantity", "unit_price",
            "unit_cost", "discount_pct", "payment_method", "payment_status", "payment_date"]
    return out[cols]


def add_quality_issues(sales, expenses, customers):
    """Inject problems the pipeline must handle.

    Blank values can be recovered safely. Invalid rows are EXTRA rows with new
    ids, so rejecting them never breaks reconciliation with inventory.
    """
    # Dates become text first, so bad values can be mixed into the same columns.
    sales = sales.assign(sale_date=sales["sale_date"].dt.strftime("%Y-%m-%d"),
                         payment_date=sales["payment_date"].dt.strftime("%Y-%m-%d")).astype(object)
    expenses = expenses.assign(expense_date=expenses["expense_date"].dt.strftime("%Y-%m-%d"),
                               paid_date=expenses["paid_date"].dt.strftime("%Y-%m-%d"))
    # Recoverable gaps
    zero_discount = sales.index[sales["discount_pct"] == 0]
    sales.loc[rng.choice(zero_discount, 220, replace=False), "discount_pct"] = None
    sales.loc[rng.choice(sales.index, 150, replace=False), "unit_price"] = None
    sales.loc[rng.choice(sales.index, 300, replace=False), "customer_id"] = None

    bad = sales.sample(180, random_state=7).copy()
    bad["sale_id"] = [f"SBAD{i:05d}" for i in range(len(bad))]
    problems = [("quantity", -3), ("quantity", None), ("product_id", "P999"),
                ("branch_id", "BR99"), ("sale_date", "not-a-date"), ("discount_pct", 250)]
    for i, index in enumerate(bad.index):
        column, value = problems[i % len(problems)]
        bad.loc[index, column] = value
    duplicates = sales.sample(250, random_state=11)
    sales = pd.concat([sales, bad, duplicates]).sample(frac=1, random_state=3)

    bad_exp = expenses.sample(12, random_state=5).astype(object)
    bad_exp["expense_id"] = [f"EBAD{i:04d}" for i in range(12)]
    bad_exp["amount"] = [-500, None, 0, "abc"] * 3
    expenses = pd.concat([expenses.astype(object), bad_exp, expenses.astype(object).sample(8, random_state=9)])

    customers = customers.astype(object)
    customers.loc[rng.choice(customers.index, 40, replace=False), "city"] = None
    customers.loc[rng.choice(customers.index, 30, replace=False), "email"] = None
    customers = pd.concat([customers, customers.sample(15, random_state=2)])
    return sales, expenses, customers


def write(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, date_format="%Y-%m-%d", lineterminator="\n")
    print(f"{path.relative_to(ROOT)}: {len(frame):,} rows")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    INCREMENTAL.mkdir(parents=True, exist_ok=True)
    branches, products, customers = build_masters()
    sales = build_sales(products, customers)
    expenses = build_expenses()
    inventory = build_inventory(sales, products)

    december = MONTHS[-1]
    base_sales = sales[sales["sale_date"] < december]
    base_exp = expenses[expenses["expense_date"] < december].copy()
    base_exp["paid_date"] = settle(base_exp, "paid_date", CUTOFF)
    new_exp = expenses[expenses["expense_date"] >= december].copy()
    new_exp["paid_date"] = settle(new_exp, "paid_date", pd.Timestamp("2026-12-31"))

    dirty_sales, dirty_exp, dirty_customers = add_quality_issues(
        finalise_sales(base_sales, CUTOFF), base_exp, customers)

    write(branches, RAW / "branches.csv")
    write(products, RAW / "products.csv")
    write(dirty_customers, RAW / "customers.csv")
    write(dirty_sales, RAW / "sales.csv")
    write(dirty_exp, RAW / "expenses.csv")
    write(inventory[inventory["snapshot_month"] < december], RAW / "inventory.csv")
    write(finalise_sales(sales[sales["sale_date"] >= december], pd.Timestamp("2026-12-31")),
          INCREMENTAL / "sales_2026_12.csv")
    write(new_exp, INCREMENTAL / "expenses_2026_12.csv")
    write(inventory[inventory["snapshot_month"] == december], INCREMENTAL / "inventory_2026_12.csv")


if __name__ == "__main__":
    main()
