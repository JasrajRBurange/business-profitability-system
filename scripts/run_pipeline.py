"""Command-line entry point: python scripts/run_pipeline.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bpcis.etl.pipeline import run_pipeline  # noqa: E402


def main() -> int:
    summary = run_pipeline(trigger="cli")
    for key, value in summary.items():
        print(f"{key:>20}: {value}")
    return 0 if summary["status"] == "SUCCESS" else 1


if __name__ == "__main__":
    sys.exit(main())
