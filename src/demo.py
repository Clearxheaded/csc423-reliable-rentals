"""Reproducible demonstration and interactive screenshot collection."""

import argparse
from pathlib import Path
import sys

from . import queries
from .create_schema import create_schema, drop_schema
from .database import DB_PATH
from .inspection import (display_query_results, display_schema,
                         display_table_contents, display_tuple_counts)
from .populate_database import populate_database

SCREENSHOT_DIR = "REPORTS/screenshots"
TABLE_SCREENSHOTS = (
    ("Outlet", "outlet.png"),
    ("Vehicle", "vehicle.png"),
    ("Client", "client.png"),
    ("HireAgreement", "hire_agreement.png"),
    ("Staff", "staff.png"),
)
QUERY_DEMOS = (
    ("Vehicles at an outlet", queries.QUERY_1, "O001", queries.vehicles_at_outlet),
    ("Client rental history (intended start before today UTC)", queries.QUERY_2,
     "C001", queries.client_hire_agreements),
    ("Employees at an outlet", queries.QUERY_3, "O001", queries.staff_at_outlet),
    ("Vehicle rental history (intended start before today UTC)", queries.QUERY_4,
     "V001", queries.vehicle_hire_agreements),
    ("Daily rental rate", queries.QUERY_5, "V001", queries.daily_rental_rate),
)


def _section(title, filename, show, *, screenshots):
    if screenshots:
        # ANSI clear screen and move cursor to the top-left (macOS Terminal).
        print("\033[2J\033[H", end="", flush=True)
    print(f"=== {title} ===\n")
    show()
    if screenshots:
        print(f"\nCapture screenshot: {SCREENSHOT_DIR}/{filename}")
        input("Press ENTER to continue...")
    else:
        print()


def _reset(db_path):
    if Path(db_path).exists():
        drop_schema(db_path)
    create_schema(db_path)


def _schema_stage(db_path, screenshots):
    _section("Stage 1: Schema structure", "schema/structure.png",
             lambda: display_schema(db_path, compact=screenshots), screenshots=screenshots)
    def show_empty_relations():
        display_tuple_counts(db_path)
        display_table_contents(db_path, compact=screenshots)
    _section("Stage 1: Empty relations", "schema/empty_relations.png",
             show_empty_relations, screenshots=screenshots)


def _population_stage(db_path, screenshots):
    _section("Stage 2: Tuple counts", "population/tuple_counts.png",
             lambda: display_tuple_counts(db_path), screenshots=screenshots)
    for table, filename in TABLE_SCREENSHOTS:
        _section(f"Stage 2: {table} contents", f"population/{filename}",
                 lambda: display_table_contents(db_path, table=table), screenshots=screenshots)


def _queries_stage(db_path, screenshots):
    for number, (title, sql, parameter, execute) in enumerate(QUERY_DEMOS, start=1):
        def show():
            print(sql)
            print(f"\nParameter: {parameter}\n")
            if number in (2, 4):
                print("Past intended starts; actual commencement/completion not verified.\n")
            display_query_results(*execute(parameter, db_path))
        _section(f"Stage 3: Query {number} — {title}", f"queries/query{number}.png",
                 show, screenshots=screenshots)


def run_demo(db_path=DB_PATH, *, stage="all", screenshots=False) -> None:
    """Reset the managed schema, then execute the requested demonstration."""
    if stage not in ("all", "schema", "population", "queries"):
        raise ValueError("Unknown demonstration stage.")
    print(f"Resetting managed schema in {Path(db_path).resolve()}")
    _reset(db_path)
    if stage in ("all", "schema"):
        _schema_stage(db_path, screenshots)
    if stage in ("all", "population", "queries"):
        populate_database(db_path)
    if stage in ("all", "population"):
        _population_stage(db_path, screenshots)
    if stage in ("all", "queries"):
        _queries_stage(db_path, screenshots)
    print("Demonstration completed successfully.")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Reliable Rentals demonstration. Resets the managed schema and deletes its data."
    )
    parser.add_argument("--stage", choices=("all", "schema", "population", "queries"), default="all")
    parser.add_argument("--screenshots", action="store_true", help="Pause after each evidence section.")
    args = parser.parse_args(argv)
    try:
        run_demo(stage=args.stage, screenshots=args.screenshots)
    except KeyboardInterrupt:
        print("\nDemonstration interrupted.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Demonstration failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
