"""PostgreSQL connection helpers."""
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2 import extensions, sql

from bpcis.config import Settings, get_settings

# Return NUMERIC columns as float so Pandas can do arithmetic on them.
# Money is still stored and computed exactly (NUMERIC) inside the database.
extensions.register_type(
    extensions.new_type(
        extensions.DECIMAL.values,
        "NUMERIC_AS_FLOAT",
        lambda value, _cursor: float(value) if value is not None else None,
    )
)

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


@contextmanager
def get_connection(settings: Settings | None = None):
    """Yield a connection; commit on success, roll back on any error."""
    s = settings or get_settings()
    conn = psycopg2.connect(
        host=s.db_host, port=s.db_port, dbname=s.db_name,
        user=s.db_user, password=s.db_password, connect_timeout=5,
        options=f"-c search_path={s.db_schema}",
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def read_df(query: str, params: dict | None = None, settings: Settings | None = None) -> pd.DataFrame:
    with get_connection(settings) as conn, conn.cursor() as cur:
        cur.execute(query, params)
        columns = [col[0] for col in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=columns)


def init_db(settings: Settings | None = None) -> None:
    """Create the schema and tables. Safe to run repeatedly."""
    s = settings or get_settings()
    with get_connection(s) as conn, conn.cursor() as cur:
        # Serialise concurrent initialisation (two browser tabs on first start).
        cur.execute("SELECT pg_advisory_xact_lock(815001)")
        cur.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(s.db_schema)))
        cur.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
