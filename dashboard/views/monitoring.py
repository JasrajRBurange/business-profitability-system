import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from bpcis.analytics import queries
from bpcis.config import get_settings
from bpcis.etl.pipeline import PipelineBusy, run_pipeline
from components import ui


def _run_button() -> None:
    if not get_settings().allow_public_etl:
        st.info("Read-only demo mode: pipeline runs are disabled on this public deployment.", icon=":material/lock:")
        return
    if st.button("Run ETL pipeline", type="primary", icon=":material/play_arrow:", width="stretch"):
        try:
            with st.spinner("Extracting, validating, and loading warehouse data…"):
                summary = run_pipeline(trigger="dashboard")
        except PipelineBusy as exc:
            st.warning(str(exc))
            return
        st.cache_data.clear()
        st.session_state["last_result"] = summary
        st.rerun()


def render() -> None:
    runs = queries.pipeline_runs()
    has_runs = not runs.empty
    latest_status = str(runs.iloc[0]["status"]) if has_runs else "IDLE"

    ui.header(
        "Pipeline Monitoring",
        "ETL orchestration health, data quality audit trail, and run execution history.",
        eyebrow="Data Operations · Control Center",
        badge=f"Latest: {latest_status}" if has_runs else "No runs yet",
    )

    result = st.session_state.pop("last_result", None)
    if result and result["status"] == "SUCCESS":
        st.success(
            f"Run {result['run_id']} succeeded in {result['duration_seconds']}s — "
            f"{result['records_inserted']:,} inserted, {result['records_updated']:,} updated, "
            f"{result['records_unchanged']:,} unchanged."
        )
    elif result:
        st.error(f"Run {result['run_id']} failed: {result['error_message']}")

    if not has_runs:
        ui.status_banner("RUNNING", "Pipeline has not executed yet", "Trigger your first run to populate PostgreSQL.", "Waiting")
        _run_button()
        return

    last = runs.iloc[0]
    local = runs["started_at"].map(lambda t: pd.Timestamp(t).tz_convert("Asia/Kolkata").tz_localize(None))
    runs = runs.assign(started_at=local)
    duration = "—" if pd.isna(last["duration_seconds"]) else f"{last['duration_seconds']:.2f}s"

    banner_col, btn_col = st.columns([4, 1], vertical_alignment="center")
    with banner_col:
        ui.status_banner(
            last["status"],
            f"Latest Run #{last['run_id']} — {last['status']}",
            f"Started {local.iloc[0]:%d %b %Y, %H:%M:%S} IST · Triggered by {last['triggered_by']}",
            f"Completed in {duration}",
        )
    with btn_col:
        _run_button()

    ui.kpi_cards([
        {
            "label": "Status",
            "value": last["status"],
            "note": f"Run #{last['run_id']}",
            "accent": ui.TEAL if last["status"] == "SUCCESS" else ui.ROSE,
            "icon": "status",
            "pill": "Healthy" if last["status"] == "SUCCESS" else "Attention",
            "pill_tone": "success" if last["status"] == "SUCCESS" else "danger",
        },
        {
            "label": "Extracted",
            "value": f"{last['records_extracted']:,}",
            "note": "Rows read from CSV",
            "accent": ui.PRIMARY,
            "icon": "rows",
        },
        {
            "label": "Processed",
            "value": f"{last['records_processed']:,}",
            "note": f"{last['records_inserted']:,} new rows",
            "accent": ui.TEAL,
            "icon": "valid",
        },
        {
            "label": "Invalid",
            "value": f"{last['invalid_records']:,}",
            "note": "Rejected with reason",
            "accent": ui.ROSE,
            "icon": "invalid",
        },
        {
            "label": "Duplicates",
            "value": f"{last['duplicate_records']:,}",
            "note": "Deduplicated",
            "accent": ui.AMBER,
            "icon": "dup",
        },
        {
            "label": "Processing Time",
            "value": duration,
            "note": f"{last['values_filled']:,} blanks filled",
            "accent": ui.SLATE,
            "icon": "clock",
        },
    ])

    success = int((runs["status"] == "SUCCESS").sum())
    failed = int((runs["status"] == "FAILED").sum())
    history = runs.sort_values("run_id")

    ui.section("Execution Telemetry", f"{len(runs)} run(s) recorded · {success} succeeded · {failed} failed")
    t_col, q_col = st.columns(2, gap="medium")
    with t_col:
        fig = px.bar(
            history,
            x="run_id",
            y="duration_seconds",
            color="status",
            text="duration_seconds",
            color_discrete_map={"SUCCESS": ui.TEAL, "FAILED": ui.ROSE, "RUNNING": ui.AMBER},
            labels={"run_id": "Run #", "duration_seconds": "Seconds"},
        )
        fig.update_traces(texttemplate="%{y:.2f}s", textposition="outside", cliponaxis=False)
        fig.update_xaxes(type="category")
        ui.chart(fig, "Processing Time by Run", height=320, subtitle="End-to-end ETL duration")
    with q_col:
        q_fig = go.Figure([
            go.Bar(x=history["run_id"].astype(str), y=history["records_processed"], name="Processed", marker_color=ui.TEAL),
            go.Bar(x=history["run_id"].astype(str), y=history["invalid_records"], name="Invalid", marker_color=ui.ROSE),
            go.Bar(x=history["run_id"].astype(str), y=history["duplicate_records"], name="Duplicates", marker_color=ui.AMBER),
        ])
        q_fig.update_layout(barmode="stack", bargap=0.32)
        q_fig.update_xaxes(title_text="Run #", type="category")
        q_fig.update_yaxes(title_text="Records")
        ui.chart(q_fig, "Data Quality Split", height=320, subtitle="Valid, rejected, and duplicate rows per run")

    ui.section("Execution History", "Full audit log of recent pipeline runs")
    ui.table(
        runs,
        {
            "run_id": "Run",
            "started_at": st.column_config.DatetimeColumn("Started (IST)", format="DD MMM YY, HH:mm:ss"),
            "status": "Status",
            "triggered_by": "Trigger",
            "records_extracted": "Extracted",
            "records_processed": "Processed",
            "records_inserted": "Inserted",
            "records_updated": "Updated",
            "records_unchanged": "Unchanged",
            "invalid_records": "Invalid",
            "duplicate_records": "Duplicates",
            "duration_seconds": st.column_config.NumberColumn("Seconds", format="%.2fs"),
        },
    )

    ui.section("Diagnostics & Logs", "Inspect errors, rejected records, and pipeline log output")
    errors, rejected, logs = st.tabs(["Run errors", "Rejected records", "Log file"])
    with errors:
        failures = runs[runs["status"] == "FAILED"]
        if failures.empty:
            st.success("All recorded runs completed without errors.")
        else:
            ui.table(failures, {"run_id": "Run", "started_at": "Started (IST)", "error_message": "Error"})
    with rejected:
        run_id = st.selectbox("Select run", runs["run_id"].tolist())
        bad = queries.rejected_records(int(run_id))
        if bad.empty:
            st.info("No rejected records for this run.")
        else:
            reason_counts = bad["reason"].value_counts().reset_index()
            reason_counts.columns = ["reason", "count"]
            r_fig = px.bar(
                reason_counts.head(8),
                x="count",
                y="reason",
                orientation="h",
                color_discrete_sequence=[ui.ROSE],
                labels={"count": "Rows", "reason": ""},
            )
            r_fig.update_yaxes(categoryorder="total ascending")
            ui.chart(r_fig, "Top Rejection Reasons", height=260, subtitle=f"Run #{run_id} · {len(bad):,} rejected rows")
            ui.table(bad, {"dataset": "Dataset", "record_key": "Key", "reason": "Reason", "raw_record": "Raw Record"})
            st.download_button(
                "Download rejected rows",
                bad.to_csv(index=False),
                f"rejected_run_{run_id}.csv",
                "text/csv",
                icon=":material/download:",
            )
    with logs:
        path = get_settings().log_dir / "pipeline.log"
        if path.exists():
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]
            st.caption(f"Showing last {len(lines)} line(s) from logs/pipeline.log")
            st.code("\n".join(lines), language="log")
        else:
            st.info("No log file yet.")
