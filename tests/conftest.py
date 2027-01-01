import shutil
import sys
from dataclasses import replace
from pathlib import Path

import psycopg2
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bpcis.config import get_settings  # noqa: E402
from bpcis.db.connection import get_connection  # noqa: E402

SAMPLE = Path(__file__).parent / "fixtures"


@pytest.fixture
def test_settings(tmp_path):
    """An isolated schema and data folder, so tests never touch your real data."""
    settings = replace(get_settings(), db_schema="bpcis_test", data_dir=tmp_path, log_dir=tmp_path / "logs")
    try:
        with get_connection(settings) as conn, conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS bpcis_test CASCADE")
    except psycopg2.OperationalError:
        pytest.skip("PostgreSQL is not reachable; run: docker compose up -d db")
    shutil.copytree(SAMPLE, settings.raw_dir)
    yield settings
    with get_connection(settings) as conn, conn.cursor() as cur:
        cur.execute("DROP SCHEMA IF EXISTS bpcis_test CASCADE")
