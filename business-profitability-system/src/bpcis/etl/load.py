"""Loading: idempotent upserts keyed on each table's primary key."""
from dataclasses import dataclass

import pandas as pd
from psycopg2 import sql
from psycopg2.extras import Json, execute_values

from bpcis.etl.extract import DATASETS
from bpcis.etl.transform import KEYS

INTEGER_COLUMNS = {"quantity", "opening_stock", "units_received", "units_sold", "closing_stock"}


@dataclass
class LoadStats:
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0


def to_rows(df: pd.DataFrame, columns: list[str]) -> list[tuple]:
    """Convert a DataFrame to plain Python tuples (NaN/NaT/NA become None)."""
    series = []
    for col in columns:
        values = df[col]
        if pd.api.types.is_datetime64_any_dtype(values):
            series.append([None if pd.isna(v) else v.date() for v in values])
        elif col in INTEGER_COLUMNS:
            series.append([None if pd.isna(v) else int(v) for v in values])
        else:
            series.append([None if pd.isna(v) else v for v in values])
    return list(zip(*series))


def upsert(cur, table: str, df: pd.DataFrame) -> LoadStats:
    """Insert new rows, update changed rows, leave identical rows alone."""
    if df.empty:
        return LoadStats()
    columns, keys = DATASETS[table], KEYS[table]
    others = [c for c in columns if c not in keys]
    ids = lambda names, prefix=None: sql.SQL(", ").join(
        sql.Identifier(prefix, n) if prefix else sql.Identifier(n) for n in names
    )
    query = sql.SQL(
        "INSERT INTO {table} AS t ({columns}) VALUES %s "
        "ON CONFLICT ({keys}) DO UPDATE SET {updates} "
        "WHERE ({current}) IS DISTINCT FROM ({incoming}) "
        "RETURNING (xmax = 0)"  # true for a fresh insert, false for an update
    ).format(
        table=sql.Identifier(table),
        columns=ids(columns),
        keys=ids(keys),
        updates=sql.SQL(", ").join(
            sql.SQL("{c} = EXCLUDED.{c}").format(c=sql.Identifier(c)) for c in others
        ),
        current=ids(others, "t"),
        incoming=sql.SQL(", ").join(sql.SQL("EXCLUDED.{}").format(sql.Identifier(c)) for c in others),
    )
    returned = execute_values(cur, query.as_string(cur), to_rows(df, columns), page_size=5000, fetch=True)
    inserted = sum(1 for (is_new,) in returned if is_new)
    return LoadStats(inserted, len(returned) - inserted, len(df) - len(returned))


def save_rejected(cur, run_id: int, dataset: str, rejected: pd.DataFrame) -> None:
    if rejected.empty:
        return
    rows = []
    for record in rejected.to_dict("records"):
        key, reason = record.pop("record_key"), record.pop("reason")
        raw = {k: (None if pd.isna(v) else str(v)) for k, v in record.items()}
        rows.append((run_id, dataset, key[:80], reason, Json(raw)))
    execute_values(
        cur,
        "INSERT INTO rejected_records (run_id, dataset, record_key, reason, raw_record) VALUES %s",
        rows,
    )
