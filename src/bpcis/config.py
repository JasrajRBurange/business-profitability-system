"""Settings, read from environment variables (and an optional .env file)."""
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_env_file(path: Path) -> None:
    """Minimal .env reader for local runs. Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_env_file(ROOT / ".env")


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: _env("DATABASE_URL", ""))
    db_host: str = field(default_factory=lambda: _env("POSTGRES_HOST", "localhost"))
    db_port: int = field(default_factory=lambda: int(_env("POSTGRES_PORT", "5433")))
    db_name: str = field(default_factory=lambda: _env("POSTGRES_DB", "bpcis"))
    db_user: str = field(default_factory=lambda: _env("POSTGRES_USER", "bpcis"))
    db_password: str = field(default_factory=lambda: _env("POSTGRES_PASSWORD", "bpcis_local_password"))
    db_sslmode: str = field(default_factory=lambda: _env("POSTGRES_SSLMODE", ""))
    db_schema: str = field(default_factory=lambda: _env("DB_SCHEMA", "public"))
    allow_public_etl: bool = field(default_factory=lambda: _env_bool("ALLOW_PUBLIC_ETL", True))
    data_dir: Path = field(default_factory=lambda: Path(_env("DATA_DIR", str(ROOT / "data"))))
    log_dir: Path = field(default_factory=lambda: Path(_env("LOG_DIR", str(ROOT / "logs"))))

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def rejected_dir(self) -> Path:
        return self.data_dir / "rejected"


def get_settings() -> Settings:
    return Settings()
