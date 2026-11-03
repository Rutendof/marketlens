"""Command-line entry point.

    python -m app.cli import-faostat data/raw/faostat_prices/Prices_E_All_Data_(Normalized).csv \
        --downloaded-at 2026-11-03 --source-last-modified 2026-10-09
"""
import argparse
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

from app.core.db import engine
from app.models.enums import ImportStatus
from app.services.ingestion import import_faostat


def _date(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=UTC)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="MarketLens data tools")
    commands = parser.add_subparsers(dest="command", required=True)

    faostat_cmd = commands.add_parser("import-faostat", help="Import a FAOSTAT Producer Prices CSV")
    faostat_cmd.add_argument("path", type=Path)
    faostat_cmd.add_argument("--force", action="store_true", help="Re-run even if this file was imported")
    faostat_cmd.add_argument("--downloaded-at", type=_date, help="Date the file was downloaded (YYYY-MM-DD)")
    faostat_cmd.add_argument("--source-last-modified", type=_date,
                             help="Source's last-modified date (YYYY-MM-DD)")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    if not args.path.is_file():
        print(f"File not found: {args.path}", file=sys.stderr)
        return 2

    outcome = import_faostat(engine, args.path, force=args.force, downloaded_at=args.downloaded_at,
                             source_last_modified=args.source_last_modified)
    print(f"{outcome.status.value}: {outcome.message}")
    if outcome.status is ImportStatus.SUCCEEDED:
        print(f"  rows read  {outcome.rows_read:>10,}")
        print(f"  inserted   {outcome.inserted:>10,}")
        print(f"  updated    {outcome.updated:>10,}")
        print(f"  unchanged  {outcome.unchanged:>10,}")
        print(f"  rejected   {outcome.rejected:>10,}")
        print(f"  excluded   {outcome.excluded:>10,}")
        print(f"  quality    {outcome.validation_status.value}")
    print(f"  import log {outcome.import_log_id}")
    return 1 if outcome.status is ImportStatus.FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
