"""Orchestrates one ETL run and records what happened."""
import time

import pandas as pd

from bpcis.config import Settings, get_settings
from bpcis.db.connection import get_connection, init_db
from bpcis.etl import load, transform
from bpcis.etl.extract import DATASETS, extract
from bpcis.logging_config import get_logger

log = get_logger("bpcis.pipeline")
LOCK_ID = 815002


class PipelineBusy(Exception):
    """Another run already holds the pipeline lock."""


def _existing(cur, table: str, columns: str) -> pd.DataFrame:
    """Reference data already in the database (for batches without master files)."""
    cur.execute(f"SELECT {columns} FROM {table}")  # fixed internal names only
    return pd.DataFrame(cur.fetchall(), columns=[c.strip() for c in columns.split(",")])


def _transform(cur, frames: dict) -> dict[str, transform.CleanResult]:
    results = {
        "branches": transform.clean_branches(frames["branches"]),
        "products": transform.clean_products(frames["products"]),
        "customers": transform.clean_customers(frames["customers"]),
    }
    branch_ids = set(results["branches"].valid["branch_id"]) | set(_existing(cur, "branches", "branch_id")["branch_id"])
    customer_ids = (set(results["customers"].valid["customer_id"])
                    | set(_existing(cur, "customers", "customer_id")["customer_id"]))
    # Batch values come last so they override what is already stored.
    parts = [_existing(cur, "products", "product_id, unit_price, unit_cost"),
             results["products"].valid[["product_id", "unit_price", "unit_cost"]]]
    parts = [p for p in parts if not p.empty]
    products = (pd.concat(parts).drop_duplicates("product_id", keep="last") if parts
                else pd.DataFrame(columns=["product_id", "unit_price", "unit_cost"]))

    results["sales"] = transform.clean_sales(frames["sales"], branch_ids, products, customer_ids)
    results["expenses"] = transform.clean_expenses(frames["expenses"], branch_ids)
    results["inventory"] = transform.clean_inventory(frames["inventory"], branch_ids, set(products["product_id"]))
    return results


def _write_outputs(settings: Settings, run_id: int, results: dict) -> None:
    """Keep cleaned and rejected data on disk, separate from the raw files."""
    try:
        settings.processed_dir.mkdir(parents=True, exist_ok=True)
        settings.rejected_dir.mkdir(parents=True, exist_ok=True)
        rejected = []
        for name, result in results.items():
            result.valid.to_csv(settings.processed_dir / f"{name}.csv", index=False, date_format="%Y-%m-%d")
            if not result.rejected.empty:
                rejected.append(result.rejected.assign(dataset=name))
        if rejected:
            pd.concat(rejected).to_csv(settings.rejected_dir / f"run_{run_id}.csv", index=False)
    except OSError as exc:  # the database load already succeeded
        log.warning("Run %s: could not write output files: %s", run_id, exc)


def _finish_run(settings: Settings, run_id: int, status: str, stats: dict, started: float, error: str | None) -> dict:
    stats = {**stats, "status": status, "error_message": error,
             "duration_seconds": round(time.perf_counter() - started, 2)}
    assignments = ", ".join(f"{column} = %({column})s" for column in stats)
    with get_connection(settings) as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE pipeline_runs SET {assignments}, finished_at = clock_timestamp() "
                    "WHERE run_id = %(run_id)s", {**stats, "run_id": run_id})
    return {**stats, "run_id": run_id}


def _execute(settings: Settings, trigger: str) -> dict:
    started = time.perf_counter()
    with get_connection(settings) as conn, conn.cursor() as cur:
        # We hold the lock, so any run still marked RUNNING was interrupted.
        cur.execute("UPDATE pipeline_runs SET status = 'FAILED', finished_at = now(), "
                    "error_message = 'Run was interrupted' WHERE status = 'RUNNING'")
        cur.execute("INSERT INTO pipeline_runs (triggered_by) VALUES (%s) RETURNING run_id", (trigger,))
        run_id = cur.fetchone()[0]

    stats: dict = {}
    log.info("Run %s started (%s)", run_id, trigger)
    try:
        frames = extract(settings.raw_dir)
        stats["records_extracted"] = sum(len(f) for f in frames.values())
        log.info("Run %s extracted %s records", run_id, stats["records_extracted"])

        # One transaction: either every table is loaded or none is.
        with get_connection(settings) as conn, conn.cursor() as cur:
            results = _transform(cur, frames)
            totals = load.LoadStats()
            for name in DATASETS:
                result = results[name]
                loaded = load.upsert(cur, name, result.valid)
                load.save_rejected(cur, run_id, name, result.rejected)
                totals.inserted += loaded.inserted
                totals.updated += loaded.updated
                totals.unchanged += loaded.unchanged
                log.info("Run %s %-9s valid=%s invalid=%s duplicate=%s inserted=%s updated=%s",
                         run_id, name, len(result.valid), len(result.rejected), result.duplicates,
                         loaded.inserted, loaded.updated)

        stats.update(
            records_processed=sum(len(r.valid) for r in results.values()),
            records_inserted=totals.inserted,
            records_updated=totals.updated,
            records_unchanged=totals.unchanged,
            invalid_records=sum(len(r.rejected) for r in results.values()),
            duplicate_records=sum(r.duplicates for r in results.values()),
            values_filled=sum(r.filled for r in results.values()),
        )
        _write_outputs(settings, run_id, results)
        summary = _finish_run(settings, run_id, "SUCCESS", stats, started, None)
        log.info("Run %s succeeded in %ss", run_id, summary["duration_seconds"])
        return summary
    except Exception as exc:  # record every failure, whatever its cause
        log.exception("Run %s failed", run_id)
        return _finish_run(settings, run_id, "FAILED", stats, started, f"{type(exc).__name__}: {exc}"[:2000])


def run_pipeline(trigger: str = "manual", settings: Settings | None = None) -> dict:
    """Run the ETL once. Returns the run summary; check `status`."""
    settings = settings or get_settings()
    init_db(settings)
    with get_connection(settings) as lock_conn:
        lock_conn.autocommit = True
        with lock_conn.cursor() as cur:
            # Scoped by schema so tests never block the real pipeline.
            cur.execute("SELECT pg_try_advisory_lock(%s, hashtext(%s))", (LOCK_ID, settings.db_schema))
            if not cur.fetchone()[0]:
                raise PipelineBusy("The pipeline is already running. Try again in a moment.")
        return _execute(settings, trigger)  # lock is released when the connection closes
