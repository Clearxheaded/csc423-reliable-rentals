"""Non-destructive schema creation and explicit schema deletion."""

from contextlib import closing

from .database import DB_PATH, PROJECT_ROOT, execute_script_transaction, get_connection

SQL_DIR = PROJECT_ROOT / "sql"


def create_schema(db_path=DB_PATH) -> None:
    """Create missing tables and triggers in one transaction."""
    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    trigger_sql = (SQL_DIR / "triggers.sql").read_text(encoding="utf-8")
    with closing(get_connection(db_path, mode="rwc")) as conn:
        execute_script_transaction(conn, schema_sql + "\n" + trigger_sql)


def drop_schema(db_path=DB_PATH) -> None:
    """Remove managed tables and their data, retaining the database file."""
    drop_sql = (SQL_DIR / "drop_schema.sql").read_text(encoding="utf-8")
    with closing(get_connection(db_path, mode="rw")) as conn:
        execute_script_transaction(conn, drop_sql)
