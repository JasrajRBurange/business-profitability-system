# Architecture

```mermaid
flowchart LR
    RAW[(data/raw CSVs)] --> EX[Extract]
    EX --> TR[Validate and transform<br/>Pandas]
    TR -->|valid| LD[Load<br/>upsert in one transaction]
    TR -->|invalid| REJ[(rejected_records<br/>data/rejected)]
    TR --> PROC[(data/processed)]
    LD --> DB[(PostgreSQL)]
    REJ --> DB
    EX -. status, counts, duration .-> RUNS[(pipeline_runs)]
    RUNS --- DB
    DB --> Q[analytics/queries.py<br/>SQL aggregation]
    Q --> CALC[business/calculations.py<br/>pure functions]
    CALC --> BI[BI pages<br/>Streamlit + Plotly]
    DB --> MON[Pipeline Monitoring page]
    MON -->|Run button| EX
```

## Layers

| Folder | Responsibility |
|---|---|
| `src/bpcis/config.py`, `logging_config.py` | Settings and logging |
| `src/bpcis/db` | Connections and schema |
| `src/bpcis/etl` | Extract, transform, load, orchestration |
| `src/bpcis/analytics` | SQL queries |
| `src/bpcis/business` | Business rules, no I/O |
| `dashboard` | Presentation only |

## Design decisions

- **Upsert, not truncate-and-reload.** `ON CONFLICT DO UPDATE ... WHERE IS DISTINCT FROM`
  makes reruns safe and reports inserted, updated and unchanged rows.
- **One transaction per load.** A failure leaves the database as it was.
- **Advisory lock.** Two runs cannot overlap.
- **Full file read each run.** Incremental behaviour comes from the upsert. This is simple
  and fine at this size; large volumes would need a watermark or file-tracking table.
- **Deletes are not propagated.** Removing a CSV row does not remove it from the database.
