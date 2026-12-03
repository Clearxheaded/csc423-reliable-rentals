import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "reliable_rentals.db"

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

-- Enforce date of birth < today and no overlapping rentals for the same vehicle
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


def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(db_path=DB_PATH, reset=True):
    with closing(get_connection(db_path)) as conn:
        if reset:
            conn.executescript(DROP_SQL)
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def verify_schema(db_path=DB_PATH):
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
            for _, name, col_type, notnull, _, pk in cols:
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
            for _, idx_name, _, origin, _ in indexes:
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


if __name__ == "__main__":
    create_schema()
    verify_schema()
