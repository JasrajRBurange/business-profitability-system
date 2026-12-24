import pandas as pd
import plotly.express as px
import streamlit as st

from bpcis.analytics import queries
from bpcis.config import get_settings
from bpcis.etl.pipeline import PipelineBusy, run_pipeline
from components import ui


def _run_button() -> None:
    if st.button("Run ETL pipeline", type="primary", icon=":material/play_arrow:"):
        try:
            with st.spinner("Extracting, validating and loading…"):
                summary = run_pipeline(trigger="dashboard")
        except PipelineBusy as exc:
            st.warning(str(exc))
            return
        st.cache_data.clear()
        st.session_state["last_result"] = summary
        st.rerun()

    result = st.session_state.pop("last_result", None)
    if result and result["status"] == "SUCCESS":
        st.success(f"Run {result['run_id']} succeeded in {result['duration_seconds']}s: "
                   f"{result['records_inserted']:,} inserted, {result['records_updated']:,} updated, "
                   f"{result['records_unchanged']:,} unchanged.")
    elif result:
        st.error(f"Run {result['run_id']} failed: {result['error_message']}")


def render() -> None:
    ui.header("Pipeline Monitoring", "ETL health, data quality and execution history")
    _run_button()
    # Never cached: this page must show the live state.
    runs = queries.pipeline_runs()
    if runs.empty:
        st.info("The pipeline has not run yet. Press the button above.")
        return

    last = runs.iloc[0]
    local = runs["started_at"].map(lambda t: pd.Timestamp(t).tz_convert("Asia/Kolkata").tz_localize(None))
    runs = runs.assign(started_at=local)
    duration = "—" if pd.isna(last["duration_seconds"]) else f"{last['duration_seconds']:.2f}s"
    st.markdown("### Latest run")
    ui.kpi_cards([
        ("Status", last["status"], f"Run {last['run_id']} · {local.iloc[0]:%d %b %Y, %H:%M} IST",
         ui.TEAL if last["status"] == "SUCCESS" else ui.ROSE),
        ("Extracted", f"{last['records_extracted']:,}", "Rows read from CSV", ui.PRIMARY),
        ("Processed", f"{last['records_processed']:,}", f"{last['records_inserted']:,} new", ui.TEAL),
        ("Invalid", f"{last['invalid_records']:,}", "Rejected with a reason", ui.ROSE),
        ("Duplicates", f"{last['duplicate_records']:,}", "Removed", ui.AMBER),
        ("Processing time", duration, f"{last['values_filled']:,} blank values filled", ui.SLATE),
    ])
    success = int((runs["status"] == "SUCCESS").sum())
    failed = int((runs["status"] == "FAILED").sum())
    st.caption(f"Runs shown: {len(runs)} · successful: {success} · failed: {failed}")

    history = runs.sort_values("run_id")
    fig = px.bar(history, x="run_id", y="duration_seconds", color="status",
                 color_discrete_map={"SUCCESS": ui.TEAL, "FAILED": ui.ROSE, "RUNNING": ui.AMBER},
                 labels={"run_id": "Run", "duration_seconds": "Seconds"})
    fig.update_xaxes(type="category")
    ui.chart(fig, "Processing time by run", 280)

    st.subheader("Execution history")
    ui.table(runs, {
        "run_id": "Run", "started_at": st.column_config.DatetimeColumn("Started (IST)", format="DD MMM YY, HH:mm:ss"),
        "status": "Status", "triggered_by": "Trigger", "records_extracted": "Extracted",
        "records_processed": "Processed", "records_inserted": "Inserted", "records_updated": "Updated",
        "records_unchanged": "Unchanged", "invalid_records": "Invalid", "duplicate_records": "Duplicates",
        "duration_seconds": "Seconds",
    })

    errors, rejected, logs = st.tabs(["Run errors", "Rejected records", "Log file"])
    with errors:
        failures = runs[runs["status"] == "FAILED"]
        if failures.empty:
            st.success("No failed runs.")
        else:
            ui.table(failures, {"run_id": "Run", "started_at": "Started (IST)", "error_message": "Error"})
    with rejected:
        run_id = st.selectbox("Run", runs["run_id"].tolist())
        bad = queries.rejected_records(int(run_id))
        if bad.empty:
            st.info("No rejected records for this run.")
        else:
            ui.table(bad, {"dataset": "Dataset", "record_key": "Key", "reason": "Reason", "raw_record": "Raw record"})
            st.download_button("Download rejected rows", bad.to_csv(index=False),
                               f"rejected_run_{run_id}.csv", "text/csv")
    with logs:
        path = get_settings().log_dir / "pipeline.log"
        if path.exists():
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]
            st.code("\n".join(lines), language="log")
        else:
            st.info("No log file yet.")
