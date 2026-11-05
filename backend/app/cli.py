"""Command-line entry point.

    python -m app.cli import-faostat data/raw/faostat_prices/Prices_E_All_Data_(Normalized).csv \
        --downloaded-at 2026-11-03 --source-last-modified 2026-10-09
    python -m app.cli import-wfp data/raw/wfp_prices/wfp_food_prices_global_2026.csv --downloaded-at 2026-11-04
"""
import argparse
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

from app.core.db import engine
from app.models.enums import ImportStatus
from app.services.ingestion import ImportOutcome, import_faostat, import_wfp

COMMANDS = {
    "import-faostat": (import_faostat, "Import a FAOSTAT Producer Prices CSV"),
    "import-wfp": (import_wfp, "Import WFP Global Food Prices CSVs (one file per year)"),
}


def _date(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=UTC)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="MarketLens data tools")
    commands = parser.add_subparsers(dest="command", required=True)

    for name, (_, help_text) in COMMANDS.items():
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("paths", type=Path, nargs="+", metavar="path")
        cmd.add_argument("--force", action="store_true", help="Re-run even if this file was imported")
        cmd.add_argument("--downloaded-at", type=_date, help="Date the file was downloaded (YYYY-MM-DD)")
        cmd.add_argument("--source-last-modified", type=_date,
                         help="Source's last-modified date (YYYY-MM-DD)")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    missing = [str(p) for p in args.paths if not p.is_file()]
    if missing:
        print(f"File not found: {', '.join(missing)}", file=sys.stderr)
        return 2

    importer = COMMANDS[args.command][0]
    failed = False
    for path in args.paths:
        print(path.name)
        outcome = importer(engine, path, force=args.force, downloaded_at=args.downloaded_at,
                           source_last_modified=args.source_last_modified)
        _report(outcome)
        failed |= outcome.status is ImportStatus.FAILED
    return 1 if failed else 0


def _report(outcome: ImportOutcome) -> None:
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


if __name__ == "__main__":
    sys.exit(main())
