# ProfitLens — Business Profitability & Cash Flow Intelligence System

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-3.0-150458?style=flat-square&logo=pandas&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.69-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-7.3-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![Docker](https://img.shields.io/badge/Docker%20Compose-Ready-2496ED?style=flat-square&logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/pytest-Included-0A9EDC?style=flat-square&logo=pytest&logoColor=white)

An end-to-end **data engineering pipeline and executive BI dashboard** for a multi-branch retail business. Raw CSV feeds are validated, cleaned, and deduplicated with Pandas, loaded idempotently into PostgreSQL, audited with a rejected-records trail, and analysed in a modern **ProfitLens** Streamlit + Plotly web app (with Light & Dark modes).

> **Note:** All data in this repository is synthetic and generated deterministically with deliberate quality issues to demonstrate real-world ETL handling.

## Key Highlights

- **Resilient ETL pipeline:** Handles duplicates, missing values, unknown IDs, bad dates, and invalid numbers without guessing.
- **Idempotent incremental loads:** Re-running the pipeline inserts zero duplicates and updates only changed rows.
- **Auditability & live monitoring:** Tracks run history, processing duration, counts, and rejected rows with exact failure reasons inside the dashboard.
- **Executive BI analytics:** Separates **accrual profit** from **cash flow**, monitors unpaid receivables, ranks SKU profitability, and measures inventory turnover & days of cover.
- **Modern ProfitLens UI:** Theme-aware SVG branding, Light & Dark modes, KPI cards with icons and margin pills, automated insight callouts, and interactive Plotly visuals.
- **Reproducible & tested:** One-command Docker Compose setup plus unit, validation, and database tests with `pytest`.

## Architecture

```mermaid
flowchart LR
    CSV[(Raw CSVs)] --> ETL[Extract, validate,<br/>transform, load]
    ETL --> DB[(PostgreSQL)]
    ETL --> REJ[(Rejected rows)]
    DB --> APP[ProfitLens Streamlit App:<br/>Analytics & Monitoring]
    APP -->|Run button| ETL
```

More detail: [architecture](docs/architecture.md) · [database schema](docs/database_schema.md).

## Benchmark Run (Synthetic Data)

From a local run against 5 branches, 50 products, and 1,500 customers:

| Run | Records Extracted | Valid Inserted | Invalid Rejected | Duplicates Removed | Duration |
|---|---:|---:|---:|---:|---:|
| **Run 1 (initial load)** | 57,155 | 56,690 | 192 | 273 | 6.42s |
| **Run 2 (idempotent re-run)** | 57,155 | 0 | 192 | 273 | 3.55s |

## Screenshots

Save screenshots inside [`docs/screenshots/`](docs/screenshots/) using the filenames below, then uncomment the gallery block:

<!--
| Executive Overview (Light) | Executive Overview (Dark) |
|---|---|
| ![Executive Overview Light](docs/screenshots/overview-light.png) | ![Executive Overview Dark](docs/screenshots/overview-dark.png) |

| Profitability Matrix | Pipeline Monitoring |
|---|---|
| ![Profitability Matrix](docs/screenshots/profitability.png) | ![Pipeline Monitoring](docs/screenshots/monitoring.png) |
-->

## Quick Start (Docker Desktop)

Start Docker Desktop, then in PowerShell from the repository root:

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

Open <http://localhost:8501>, go to **Pipeline Monitoring**, and click **Run ETL pipeline**.

| Task | Command |
|---|---|
| Run the ETL from the terminal | `docker compose exec app python scripts/run_pipeline.py` |
| Run tests | `docker compose exec app pytest` |
| Follow logs | `docker compose logs -f app` |
| Open a SQL prompt | `docker compose exec db psql -U bpcis -d bpcis` |
| Stop (keeps data) | `docker compose down` |
| Delete the database | `docker compose down -v` |
| Rebuild after code changes | `docker compose up -d --build` |

## Demonstrate Incremental Loading

After the first run, add the December 2026 batch and run the pipeline again:

```powershell
Copy-Item data\incremental\*.csv data\raw\
docker compose exec app python scripts/run_pipeline.py
```

Only the new records are inserted. A third run inserts nothing. To undo, delete
`data\raw\*_2026_12.csv`, run `docker compose down -v`, and start again.

## Run Without Docker for the App (Development)

```powershell
docker compose up -d db
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH = "src"
streamlit run dashboard/app.py
```

Stop the `app` container first if it is using port 8501.

## Regenerate the Data

```powershell
docker compose exec app python scripts/generate_data.py
```

The generator uses a fixed seed. The raw files contain deliberate problems: duplicate rows,
blank values, unknown IDs, bad dates, and negative or non-numeric values.

## Business Definitions & Assumptions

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

## Data Rules

- Duplicates are matched on the primary key; the last occurrence wins.
- Blank discount becomes 0, blank price or cost comes from the product, blank payment
  method becomes `Unknown`, blank customer means a walk-in.
- Anything else that is missing or inconsistent is rejected, never guessed.
- CSV dates must be `YYYY-MM-DD`.

## Project Structure

```text
business-profitability-system/
├── .streamlit/         Streamlit theme & server configuration
├── dashboard/          ProfitLens app (assets, components, views)
├── data/               raw, processed, rejected, incremental datasets
├── docs/               architecture, database schema, screenshots
├── logs/               pipeline execution logs (gitignored)
├── scripts/            data generator and pipeline CLI
├── sql/                standalone SQL analysis queries
├── src/bpcis/          config, db, etl, analytics, business modules
├── tests/              pytest unit, validation, and DB tests
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── pytest.ini
├── README.md
└── requirements.txt
```

## Limitations

No user authentication, scheduling, or deletion handling. Ports are bound to localhost and
the default password is for local use only.
