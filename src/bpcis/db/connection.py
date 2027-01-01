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


def _connect_kwargs(s: Settings) -> dict:
    """Build psycopg2 kwargs for both local Docker and cloud Postgres (Neon/Supabase)."""
    kwargs: dict = {"connect_timeout": 10}
    # Avoid sending `-c search_path=public` because PgBouncer pooled URLs (e.g. Neon) reject it.
    if s.db_schema and s.db_schema != "public":
        kwargs["options"] = f"-c search_path={s.db_schema}"
    if s.db_sslmode and "sslmode=" not in s.database_url:
        kwargs["sslmode"] = s.db_sslmode
    return kwargs


@contextmanager
def get_connection(settings: Settings | None = None):
    """Yield a connection; commit on success, roll back on any error."""
    s = settings or get_settings()
    kwargs = _connect_kwargs(s)
    if s.database_url:
        conn = psycopg2.connect(s.database_url, **kwargs)
    else:
        conn = psycopg2.connect(
            host=s.db_host,
            port=s.db_port,
            dbname=s.db_name,
            user=s.db_user,
            password=s.db_password,
            **kwargs,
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
