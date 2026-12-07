"""Database paths, connection configuration, and transaction infrastructure."""

import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "reliable_rentals.db"


def get_connection(db_path=DB_PATH, *, mode="rw"):
    """Return an owned, foreign-key-enabled connection in the specified mode."""
    if mode not in ("ro", "rw", "rwc"):
        raise ValueError("Unsupported database connection mode.")

    uri = Path(db_path).resolve().as_uri() + f"?mode={mode}"
    options = {"uri": True, "isolation_level": None}
    if hasattr(sqlite3, "LEGACY_TRANSACTION_CONTROL"):
        options["autocommit"] = sqlite3.LEGACY_TRANSACTION_CONTROL

    conn = sqlite3.connect(uri, **options)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        if conn.execute("PRAGMA foreign_keys;").fetchone() != (1,):
            raise RuntimeError("Foreign key enforcement is disabled or unavailable.")
    except BaseException:
        conn.close()
        raise
    return conn


def execute_script_transaction(conn, sql: str) -> None:
    """Execute trusted SQL without embedded transaction boundaries atomically."""
    if conn.in_transaction:
        raise RuntimeError("An active transaction already exists.")
    try:
        conn.executescript("BEGIN;\n" + sql + "\nCOMMIT;")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise
