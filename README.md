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

## Benchmark Run (Synthetic Retail Dataset)

Results recorded in a local run against 5 branches, 50 products, and 1,500 customers:

| Run | Records Extracted | Valid Inserted | Invalid Rejected | Duplicates Removed | Duration |
|---|---:|---:|---:|---:|---:|
| **Run 1 (initial load)** | 57,155 | 56,690 | 192 | 273 | 6.42s |
| **Run 2 (idempotent re-run)** | 57,155 | 0 | 192 | 273 | 3.55s |

## Screenshots

> Add your screenshots to `business-profitability-system/docs/screenshots/` and they will render here automatically:
> - `overview-light.png` — Executive Overview (Light Mode)
> - `overview-dark.png` — Executive Overview (Dark Mode)
> - `profitability.png` — Profitability Matrix & SKU Rankings
> - `monitoring.png` — Pipeline Monitoring & Data Quality

<!-- Uncomment once you capture screenshots:
| Executive Overview (Light) | Executive Overview (Dark) |
|---|---|
| ![Executive Overview Light](business-profitability-system/docs/screenshots/overview-light.png) | ![Executive Overview Dark](business-profitability-system/docs/screenshots/overview-dark.png) |

| Profitability Matrix | Pipeline Monitoring |
|---|---|
| ![Profitability Matrix](business-profitability-system/docs/screenshots/profitability.png) | ![Pipeline Monitoring](business-profitability-system/docs/screenshots/monitoring.png) |
-->

## Full Documentation

The complete project lives in [`business-profitability-system/`](business-profitability-system/):
- [Project README & setup guide](business-profitability-system/README.md)
- [Architecture](business-profitability-system/docs/architecture.md)
- [Database schema](business-profitability-system/docs/database_schema.md)

## Quick Start

```powershell
cd business-profitability-system
Copy-Item .env.example .env
docker compose up -d --build
```

Open <http://localhost:8501>, go to **Pipeline Monitoring**, and click **Run ETL pipeline**.
