"""Part 3.1: Create the Reliable Rentals SQLite database schema using embedded SQL.

Implements all five 3NF relations, primary keys, foreign keys, alternate keys,
required-data (NOT NULL) constraints, domain (CHECK) constraints, and business-rule
triggers identified in Part 2.
"""

from __future__ import annotations

import argparse
from contextlib import closing
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "reliable_rentals.db"

DROP_SQL = """
DROP TRIGGER IF EXISTS trg_hire_no_overlap_update;
DROP TRIGGER IF EXISTS trg_hire_no_overlap_insert;
DROP TRIGGER IF EXISTS trg_staff_dob_update;
DROP TRIGGER IF EXISTS trg_staff_dob_insert;
DROP TRIGGER IF EXISTS trg_client_dob_update;
DROP TRIGGER IF EXISTS trg_client_dob_insert;

DROP TABLE IF EXISTS HireAgreement;
DROP TABLE IF EXISTS Staff;
DROP TABLE IF EXISTS Vehicle;
DROP TABLE IF EXISTS Client;
DROP TABLE IF EXISTS Outlet;
"""

SCHEMA_SQL = """
CREATE TABLE Outlet (
    outletNumber TEXT PRIMARY KEY NOT NULL,
    address      TEXT NOT NULL,
    phoneNumber  TEXT,
    faxNumber    TEXT
);

CREATE TABLE Vehicle (
    registrationNumber TEXT PRIMARY KEY NOT NULL,
    model              TEXT NOT NULL,
    make               TEXT NOT NULL,
    engineSize         REAL CHECK (engineSize IS NULL OR engineSize > 0),
    capacity           INTEGER CHECK (capacity IS NULL OR capacity > 0),
    currentMileage     INTEGER CHECK (currentMileage IS NULL OR currentMileage >= 0),
    dailyHireRate      REAL NOT NULL CHECK (dailyHireRate > 0),
    outletNumber       TEXT NOT NULL,
    FOREIGN KEY (outletNumber)
        REFERENCES Outlet (outletNumber)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

CREATE TABLE Client (
    clientNumber         TEXT PRIMARY KEY NOT NULL,
    firstName            TEXT NOT NULL,
    lastName             TEXT NOT NULL,
    homeAddress          TEXT,
    phoneNumber          TEXT,
    dateOfBirth          TEXT CHECK (dateOfBirth IS NULL OR date(dateOfBirth) IS NOT NULL),
    drivingLicenseNumber TEXT NOT NULL UNIQUE
);

CREATE TABLE HireAgreement (
    hireNumber         TEXT PRIMARY KEY NOT NULL,
    clientNumber       TEXT NOT NULL,
    registrationNumber TEXT NOT NULL,
    hireStartDate      TEXT NOT NULL CHECK (date(hireStartDate) IS NOT NULL),
    hireEndDate        TEXT NOT NULL CHECK (date(hireEndDate) IS NOT NULL),
    mileageBeforeHire  INTEGER NOT NULL CHECK (mileageBeforeHire >= 0),
    mileageAfterHire   INTEGER CHECK (
        mileageAfterHire IS NULL OR mileageAfterHire >= mileageBeforeHire
    ),
    CHECK (hireEndDate >= hireStartDate),
    FOREIGN KEY (clientNumber)
        REFERENCES Client (clientNumber)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    FOREIGN KEY (registrationNumber)
        REFERENCES Vehicle (registrationNumber)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

CREATE TABLE Staff (
    staffNumber     TEXT PRIMARY KEY NOT NULL,
    firstName       TEXT NOT NULL,
    lastName        TEXT NOT NULL,
    homeAddress     TEXT,
    homePhoneNumber TEXT,
    dateOfBirth     TEXT CHECK (dateOfBirth IS NULL OR date(dateOfBirth) IS NOT NULL),
    sex             TEXT CHECK (sex IS NULL OR sex IN ('M', 'F', 'O')),
    dateJoined      TEXT CHECK (dateJoined IS NULL OR date(dateJoined) IS NOT NULL),
    jobTitle        TEXT NOT NULL,
    salary          REAL CHECK (salary IS NULL OR salary >= 0),
    outletNumber    TEXT NOT NULL,
    FOREIGN KEY (outletNumber)
        REFERENCES Outlet (outletNumber)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- Business-rule triggers (SQLite CHECK constraints cannot call date('now') or query other rows)

CREATE TRIGGER trg_client_dob_insert
BEFORE INSERT ON Client
FOR EACH ROW
WHEN NEW.dateOfBirth IS NOT NULL AND date(NEW.dateOfBirth) >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Client dateOfBirth must be earlier than the current date.');
END;

CREATE TRIGGER trg_client_dob_update
BEFORE UPDATE OF dateOfBirth ON Client
FOR EACH ROW
WHEN NEW.dateOfBirth IS NOT NULL AND date(NEW.dateOfBirth) >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Client dateOfBirth must be earlier than the current date.');
END;

CREATE TRIGGER trg_staff_dob_insert
BEFORE INSERT ON Staff
FOR EACH ROW
WHEN NEW.dateOfBirth IS NOT NULL AND date(NEW.dateOfBirth) >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Staff dateOfBirth must be earlier than the current date.');
END;

CREATE TRIGGER trg_staff_dob_update
BEFORE UPDATE OF dateOfBirth ON Staff
FOR EACH ROW
WHEN NEW.dateOfBirth IS NOT NULL AND date(NEW.dateOfBirth) >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Staff dateOfBirth must be earlier than the current date.');
END;

CREATE TRIGGER trg_hire_no_overlap_insert
BEFORE INSERT ON HireAgreement
FOR EACH ROW
WHEN EXISTS (
    SELECT 1
    FROM HireAgreement
    WHERE registrationNumber = NEW.registrationNumber
      AND NEW.hireStartDate <= hireEndDate
      AND NEW.hireEndDate >= hireStartDate
)
BEGIN
    SELECT RAISE(ABORT, 'Overlapping hire agreement exists for this vehicle.');
END;

CREATE TRIGGER trg_hire_no_overlap_update
BEFORE UPDATE OF registrationNumber, hireStartDate, hireEndDate ON HireAgreement
FOR EACH ROW
WHEN EXISTS (
    SELECT 1
    FROM HireAgreement
    WHERE registrationNumber = NEW.registrationNumber
      AND hireNumber != NEW.hireNumber
      AND NEW.hireStartDate <= hireEndDate
      AND NEW.hireEndDate >= hireStartDate
)
BEGIN
    SELECT RAISE(ABORT, 'Overlapping hire agreement exists for this vehicle.');
END;
"""


def get_connection(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with foreign key enforcement enabled."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(db_path: Path | str = DEFAULT_DB_PATH, reset: bool = True) -> None:
    """Create the Reliable Rentals database schema in SQLite."""
    with closing(get_connection(db_path)) as conn:
        if reset:
            conn.executescript(DROP_SQL)
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def verify_schema(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Print tables, columns, foreign keys, unique indexes, and triggers."""
    with closing(get_connection(db_path)) as conn:
        cursor = conn.cursor()

        tables = [
            row[0]
            for row in cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"
            ).fetchall()
        ]
        print(f"Database: {Path(db_path).resolve()}")
        print(f"Tables ({len(tables)}): {', '.join(tables)}\n")

        for table in tables:
            print(f"=== {table} ===")
            cols = cursor.execute(f"PRAGMA table_info({table});").fetchall()
            for cid, name, col_type, notnull, dflt, pk in cols:
                flags = []
                if pk:
                    flags.append("PK")
                if notnull:
                    flags.append("NOT NULL")
                flag_str = f" [{', '.join(flags)}]" if flags else ""
                print(f"  - {name} ({col_type}){flag_str}")

            fks = cursor.execute(f"PRAGMA foreign_key_list({table});").fetchall()
            for fk in fks:
                _, _, ref_table, from_col, to_col, on_update, on_delete, _ = fk
                print(
                    f"  -> FK {from_col} REFERENCES {ref_table}({to_col}) "
                    f"ON UPDATE {on_update} ON DELETE {on_delete}"
                )

            indexes = cursor.execute(f"PRAGMA index_list({table});").fetchall()
            for _, idx_name, is_unique, origin, _ in indexes:
                if origin == "u":
                    idx_cols = [
                        r[2]
                        for r in cursor.execute(f"PRAGMA index_info({idx_name});").fetchall()
                    ]
                    print(f"  -> AK/UNIQUE ({', '.join(idx_cols)})")
            print()

        triggers = cursor.execute(
            "SELECT name, tbl_name FROM sqlite_master WHERE type='trigger' ORDER BY tbl_name, name;"
        ).fetchall()
        print(f"Triggers ({len(triggers)}):")
        for name, tbl_name in triggers:
            print(f"  - {name} (on {tbl_name})")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create and verify the Reliable Rentals SQLite schema."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the SQLite database file (default: reliable_rentals.db)",
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Do not drop existing tables before creating the schema.",
    )
    args = parser.parse_args()

    create_schema(db_path=args.db, reset=not args.no_reset)
    verify_schema(db_path=args.db)


if __name__ == "__main__":
    main()
