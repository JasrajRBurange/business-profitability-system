# Business Profitability & Cash Flow Intelligence System

An end-to-end data pipeline and BI dashboard for a fictional multi-branch retail company.
CSV files are validated and cleaned with Pandas, upserted into PostgreSQL, and analysed in
a Streamlit app with Plotly charts. All data is synthetic.

**Stack:** Python, Pandas, NumPy, PostgreSQL, SQL, Streamlit, Plotly, Docker Compose.

## Architecture

```mermaid
flowchart LR
    CSV[(Raw CSVs)] --> ETL[Extract, validate,<br/>transform, load]
    ETL --> DB[(PostgreSQL)]
    ETL --> REJ[(Rejected rows)]
    DB --> APP[Streamlit:<br/>Analytics and Monitoring]
    APP -->|Run button| ETL
```

More detail: [architecture](docs/architecture.md), [database schema](docs/database_schema.md).

## Features

- Repeatable, incremental loading with no duplicate records
- Rejected rows stored with the reason; run history with counts and duration
- Profitability, cash flow and inventory analysis with date, branch and product filters
- Unit, validation and database tests

## Run on Windows (Docker Desktop)

Start Docker Desktop, then in PowerShell from the project folder:

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

Open <http://localhost:8501>, go to **Pipeline Monitoring** and press **Run ETL pipeline**.

| Task | Command |
|---|---|
| Run the ETL from the terminal | `docker compose exec app python scripts/run_pipeline.py` |
| Run tests | `docker compose exec app pytest` |
| Follow logs | `docker compose logs -f app` |
| Open a SQL prompt | `docker compose exec db psql -U bpcis -d bpcis` |
| Stop (keeps data) | `docker compose down` |
| Delete the database | `docker compose down -v` |
| Rebuild after code changes | `docker compose up -d --build` |

## Demonstrate incremental loading

After the first run, add the December 2026 batch and run the pipeline again:

```powershell
Copy-Item data\incremental\*.csv data\raw\
docker compose exec app python scripts/run_pipeline.py
```

Only the new records are inserted. A third run inserts nothing. To undo, delete
`data\raw\*_2026_12.csv`, run `docker compose down -v`, and start again.

## Run without Docker for the app (development)

```powershell
docker compose up -d db
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH = "src"
streamlit run dashboard/app.py
```

Stop the `app` container first if it is using port 8501.

## Regenerate the data

```powershell
docker compose exec app python scripts/generate_data.py
```

The generator uses a fixed seed. The raw files contain deliberate problems: duplicate rows,
blank values, unknown IDs, bad dates, and negative or non-numeric values.

## Business definitions and assumptions

| Measure | Definition |
|---|---|
| Revenue | quantity × unit price × (1 − discount), dated by sale date (accrual) |
| COGS | quantity × unit cost at the time of sale |
| Gross profit | revenue − COGS |
| Net profit | gross profit − operating expenses (before tax, interest and depreciation) |
| Margin | profit ÷ revenue |
| Cash inflow | net revenue of paid sales, dated by payment date |
| Cash outflow | expenses by paid date, plus stock purchases |
| Net cash flow | inflows − outflows |
| Inventory turnover | COGS ÷ average inventory at cost, annualised (× 12 ÷ months) |
| Fast / slow moving | top / bottom 20% of products by annualised turnover |
| Days of cover | current stock ÷ average daily units sold |

- Stock purchases are assumed paid on the last day of the month received.
- Stock purchases are not operating expenses; their cost reaches profit through COGS.
- Opening stock at the start of the data is assumed already paid for.
- Expenses cannot be assigned to products, so net profit and the expense breakdown are
  hidden while a product filter is active.
- Inventory is monthly, so a date filter includes every month it touches.
- Payment status reflects the data as loaded; no partial payments, returns or GST.
- Currency is INR; large values are shown in lakh (L) and crore (Cr).

## Data rules

- Duplicates are matched on the primary key; the last occurrence wins.
- Blank discount becomes 0, blank price or cost comes from the product, blank payment
  method becomes `Unknown`, blank customer means a walk-in.
- Anything else that is missing or inconsistent is rejected, never guessed.
- CSV dates must be `YYYY-MM-DD`.

## Project structure

```text
├── dashboard/          Streamlit app (views, components)
├── data/               raw, processed, rejected, incremental
├── docs/               architecture and schema
├── scripts/            data generator and pipeline CLI
├── sql/                analysis queries
├── src/bpcis/          config, db, etl, analytics, business
├── tests/              pytest suite with small fixtures
├── Dockerfile
└── docker-compose.yml
```

## Limitations

No user authentication, scheduling or deletion handling. Ports are bound to localhost and
the default password is for local use only.
