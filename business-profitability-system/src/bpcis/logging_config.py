"""Console + rotating-file logging shared by the CLI and the dashboard."""
import logging
from logging.handlers import RotatingFileHandler

from bpcis.config import get_settings


def get_logger(name: str = "bpcis") -> logging.Logger:
    root = logging.getLogger("bpcis")
    if not root.handlers:
        root.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
        console = logging.StreamHandler()
        console.setFormatter(fmt)
        root.addHandler(console)
        try:
            log_dir = get_settings().log_dir
            log_dir.mkdir(parents=True, exist_ok=True)
            file_handler = RotatingFileHandler(
                log_dir / "pipeline.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
            )
            file_handler.setFormatter(fmt)
            root.addHandler(file_handler)
        except OSError as exc:  # read-only disk should not stop the pipeline
            root.warning("File logging disabled: %s", exc)
    return logging.getLogger(name)
