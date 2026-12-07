# Database Management and Lifecycle (DML)

The database management architecture establishes the mechanisms through which the relational schema is created, removed, inspected and accessed. Its principal objectives are predictable database identity, explicit resource ownership, reliable transaction management and separation of responsibilities. Here DML is the title abbreviation for this lifecycle document, not the conventional SQL term Data Manipulation Language.

## 1. Database connection initialization

### 1.1. Responsibilities

All implementation-created connections use `get_connection()` in `src/database.py`. It opens the specified database in the requested mode, establishes explicit transaction-control configuration, enables and verifies foreign key enforcement, and transfers ownership of a successfully initialized connection to the caller. Schema creation, population, inspection and subsequent transaction management remain separate responsibilities.

### 1.2. Connection modes

| SQLite URI mode | Responsibility |
|---|---|
| `rwc` | Read and write; create database if necessary |
| `rw` | Read and write an existing database |
| `ro` | Read an existing database without write access |

| Operation | Assigned mode |
|---|---|
| Schema creation | `rwc` |
| Schema deletion | `rw` |
| Database population | `rw` |
| Schema inspection | `ro` |
| Table contents and count inspection | `ro` |
| Five embedded retrieval queries | `ro` |

The default is `rw`. Creation must be explicitly requested. Retrieval, inspection and other noncreation operations cannot silently create a database at an incorrect path. Read-only connection mode enforces the access restriction even if a retrieval function were accidentally to attempt a write. The verification suite checks that operations request their assigned modes, not just that they happen not to write.

### 1.3. Transaction-control configuration

The application manages transaction boundaries explicitly with SQL `BEGIN`, `COMMIT` and `ROLLBACK`. Python's legacy implicit transaction-opening behavior is disabled with `isolation_level=None`. On Python versions exposing `sqlite3.LEGACY_TRANSACTION_CONTROL`, that mode is explicitly selected rather than relying on a changing default; earlier Python versions use the compatible `isolation_level` configuration alone. Thus connection setup is outside an active transaction, allowing foreign key activation, and no implicit transaction is assumed when writing data.

### 1.4. Implementation

```python
def get_connection(db_path=DB_PATH, *, mode="rw"):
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
```

`Path.as_uri()` encodes filesystem characters that have special meaning in a URI. The mode parameter is restricted to the three supported values. The required `PRAGMA foreign_keys` is established before a transaction begins (SDSM §10). A failed initialization closes the connection and propagates the error rather than returning a partially configured connection.

## 2. Connection ownership and resource management

### 2.1. Ownership convention

A component acquiring a resource is responsible for releasing it unless ownership is explicitly transferred.

| Component | Ownership responsibility |
|---|---|
| `get_connection()` | Transfers a configured connection to the caller |
| Schema management functions | Acquire and close their connections |
| Population functions | Acquire and close their connections |
| Inspection functions | Acquire and close their connections |
| Query execution functions | Acquire and close their connections |
| Helpers receiving existing connections | Borrow the connection without closing it |

No globally open connection is maintained. Locally owned connections are closed on success or failure.

### 2.2. Context managers

The Python SQLite connection context manager manages transaction completion or rollback where applicable, but does not close the connection. Consequently `with get_connection() as conn:` alone is insufficient to guarantee resource cleanup. The implementation uses `contextlib.closing()`:

```python
from contextlib import closing

with closing(get_connection(db_path, mode="ro")) as conn:
    # Use the connection.
    ...
```

Connection lifetime and transaction lifetime are independent. The connection can remain open across transactions; a failed transaction need not force closure of a borrowed connection. Explicit SQL boundaries govern transactions, and resource scopes govern closure. The shared script helper borrows its connection; it must not close it.

## 3. Schema creation

### 3.1. Interface and responsibility

`create_schema(db_path=DB_PATH) -> None` in `src/create_schema.py` creates missing schema objects without deleting existing relations or records. It does not populate, display or independently verify the schema, and is not a migration operation.

### 3.2. External definitions

| File | Responsibility |
|---|---|
| `sql/schema.sql` | Five table definitions and declarative integrity constraints |
| `sql/triggers.sql` | Six validation triggers |
| `sql/drop_schema.sql` | Managed table deletion statements |

The definitions are loaded as UTF-8 text from project-relative paths. Declarative DDL is separated from procedural Python code for readability and maintenance. The five required retrieval statements and the insertion and inspection statements remain embedded in their responsible Python modules.

### 3.3. Dependency ordering

Creation order is Outlet, Client, Vehicle, Staff and HireAgreement, followed by the six triggers. The referenced relations are created before their dependents, and every trigger's associated table exists before the trigger is defined.

### 3.4. Repeated creation

All creation statements use `IF NOT EXISTS`.

| Initial state | Outcome |
|---|---|
| Empty database | Complete schema created |
| Complete correct schema | Existing objects retained |
| Partially created schema | Missing objects created where possible |
| Incompatible existing definition | No reconciliation or validation of existing definition |
| Populated correct schema | Existing records preserved |

An incompatible or externally extended schema may fail. The mechanism is not a migration or repair guarantee (SDSM §1).

### 3.5. Atomic creation and actual implementation

Both SQL files are read before database modifications begin. The concatenated definitions run in one transaction; a failed definition reverses modifications from that creation attempt. Connection creation may leave a database file even if all SQL changes are rolled back (§5.6).

```python
def create_schema(db_path=DB_PATH) -> None:
    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    trigger_sql = (SQL_DIR / "triggers.sql").read_text(encoding="utf-8")
    with closing(get_connection(db_path, mode="rwc")) as conn:
        execute_script_transaction(conn, schema_sql + "\n" + trigger_sql)
```

Success returns normally; failure propagates exceptions.

## 4. Schema deletion

### 4.1. Interface and responsibility

`drop_schema(db_path=DB_PATH) -> None` in `src/create_schema.py` removes the managed relations and their associated data. It is explicitly destructive, independent of creation, and preserves the database file itself.

### 4.2. Dependency ordering

`sql/drop_schema.sql` contains:

```sql
DROP TABLE IF EXISTS HireAgreement;
DROP TABLE IF EXISTS Staff;
DROP TABLE IF EXISTS Vehicle;
DROP TABLE IF EXISTS Client;
DROP TABLE IF EXISTS Outlet;
```

The reverse creation order removes dependents before referenced relations. Foreign key enforcement remains enabled. The logical model has no circular foreign key dependencies requiring special deletion handling. Dropping a table removes its associated triggers automatically (TDSM §12); separate trigger deletion is unnecessary.

### 4.3. Repeated deletion and file policy

| Initial state | Outcome |
|---|---|
| Complete or populated schema | Managed relations and their data removed |
| Partial schema | Remaining managed relations removed where permitted |
| Existing empty database | No action |
| Missing database file | Connection failure; no file created |

The operation does not explicitly target unrelated tables. External schema dependencies may prevent deletion or affect behavior; arbitrary extensions are not supported. All managed deletion statements execute within one transaction. A failure reverses changes from that deletion attempt.

```python
def drop_schema(db_path=DB_PATH) -> None:
    drop_sql = (SQL_DIR / "drop_schema.sql").read_text(encoding="utf-8")
    with closing(get_connection(db_path, mode="rw")) as conn:
        execute_script_transaction(conn, drop_sql)
```

### 4.4. Demonstration reset

The demonstration coordinator explicitly invokes deletion followed by creation when the database exists. Otherwise it creates the schema directly. It does not preserve prior demonstration records. This does not make ordinary schema creation destructive. The two atomic schema operations are separate transactions: the complete reset is not itself atomic across deletion and subsequent creation.

## 5. Transaction management and atomicity

### 5.1. executescript() behavior

Python's `executescript()` executes multiple statements but does not automatically provide a transaction encompassing them. Merely calling `executescript(SCHEMA_SQL)` and then committing is insufficient for an all-or-nothing schema operation. Under legacy transaction control it can commit a pending transaction before starting script execution. Calling `BEGIN` separately before `executescript()` therefore does not establish the desired script transaction under the adopted configuration.

### 5.2. Explicit boundaries within the script

SQLite supports transactional DDL. The application includes the transaction boundaries within the script submitted to `executescript()`:

```python
conn.executescript("BEGIN;\n" + sql + "\nCOMMIT;")
```

Table creation, trigger creation and table deletion can consequently participate in atomic operations.

### 5.3. Shared helper

`src/database.py` implements:

```python
def execute_script_transaction(conn, sql: str) -> None:
    if conn.in_transaction:
        raise RuntimeError("An active transaction already exists.")
    try:
        conn.executescript("BEGIN;\n" + sql + "\nCOMMIT;")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise
```

The helper borrows a connection configured for the intended explicit transaction mode. Its preconditions are that the connection has no active transaction, the SQL originates from trusted implementation sources and the script contains no independent transaction-control statements. The helper is not a general SQL sandbox or parser. It rejects an active transaction rather than implicitly committing unrelated caller modifications.

### 5.4. Failure handling

A failed statement can prevent the script from reaching `COMMIT`. If a transaction remains active, the helper rolls it back and propagates the failure. Catching `BaseException` permits cleanup for interruptions such as `KeyboardInterrupt` as well as ordinary exceptions. The error is not suppressed. A cleanup failure is also propagated; Python exception chaining retains the original failure context.

### 5.5. Transaction initiation

| Mode | General behavior |
|---|---|
| `DEFERRED` | Write access acquired when required |
| `IMMEDIATE` | Attempts to acquire write access immediately |
| `EXCLUSIVE` | Attempts to acquire write access immediately, with additional reader restrictions outside WAL mode |

The implementation uses ordinary `BEGIN` (DEFERRED). Advanced transaction scheduling and lock contention management are outside scope.

### 5.6. Atomicity boundaries

Atomicity covers the database modifications within the transaction, not all external effects. Opening a nonexistent database may create a file before schema creation begins; after a failed operation an empty file may remain. Similarly, dropping and recreating the schema are separate transactions. The demo reset, population, and subsequent inspection and retrieval do not share a single encompassing transaction. Filesystem rollback, production recovery and concurrent demonstration coordination are outside scope.

### 5.7. Population transaction

The population function uses parameterized `executemany()` batches. Because these are not a single trusted SQL script, the function explicitly begins a transaction with `conn.execute("BEGIN;")`, executes all batches in dependency order, then commits; on failure it rolls back any active transaction and propagates the exception. It uses a locally owned `rw` connection. This is implemented in `src/populate_database.py` and described in [POP](../population/POP.md) §4. Opening or entering a connection context is not relied on to begin a transaction.

## 6. Error handling and propagation

### 6.1. Exception policy

The implementation uses native exceptions, not numerical return codes for low-level database functions. A successful operation returns normally; an unsuccessful one propagates its exception.

| Exception | Representative cause |
|---|---|
| `sqlite3.IntegrityError` | Integrity constraint violation |
| `sqlite3.OperationalError` | Invalid SQL, locking, inaccessible database or read-only write attempt |
| `sqlite3.ProgrammingError` | Invalid binding or use of a closed connection |
| `sqlite3.DatabaseError` | Broader database failure |
| `RuntimeError` | Configuration or transaction precondition failure |
| `ValueError` | Unsupported connection mode or stage |
| `OSError` | Filesystem or source-file access failure |

### 6.2. Cleanup and presentation

Exceptions are caught only where meaningful cleanup or error presentation is required. Initialization closes a failed connection, transaction helpers roll back failures and local ownership scopes close resources. Failure is not printed and then silently treated as success. Cleanup failures propagate with exception chaining rather than being suppressed.

`src/demo.py` is the application boundary. Successful execution returns exit status 0; ordinary exceptions are reported to stderr with exit status 1; keyboard interruption yields status 130. Argument validation is handled by `argparse`. Lower-level functions retain exception-based interfaces.

No custom retries, automatic schema recreation in response to unexpected failure, automatic record correction, custom exception hierarchy or persistent error logging infrastructure are introduced. SQLite's ordinary internal waiting and error handling remain available under its standard configuration.

## 7. Schema and contents inspection

### 7.1. Inspection versus verification

Inspection is implemented in `src/inspection.py`. The name `display_schema()` accurately reflects its responsibility, as opposed to an earlier `verify_schema()` designation. Inspection displays actual stored metadata; structural and behavioral verification compare that state and operations against expected requirements. They remain test responsibilities.

### 7.2. Introspection mechanisms

| SQLite mechanism | Information |
|---|---|
| `sqlite_schema` | Schema objects and stored definitions |
| `pragma_table_info(?)` | Columns, declared types, nullability and primary keys |
| `pragma_foreign_key_list(?)` | Foreign keys and referential actions |
| `pragma_index_list(?)` | Indexes, origin and uniqueness |
| `pragma_index_info(?)` | Indexed attributes |

The inspection implementation uses table-valued PRAGMA functions for parameterized metadata retrieval. `sqlite_schema` is the modern name for the historical `sqlite_master` alias. The actual schema retrieval statement is:

```sql
SELECT type, name, tbl_name, sql
FROM sqlite_schema
WHERE type IN ('table', 'trigger', 'index')
ORDER BY type, name;
```

Objects are filtered to the managed relations in Python. Implicit indexes may lack an independently stored SQL creation statement; their metadata is still inspected. The full display presents SQL definitions and metadata; compact display presents data types, key designations, nullability, foreign key actions and trigger names (DEMO §4).

### 7.3. Contents and presentation

`display_table_contents()` executes the five explicitly embedded, primary-key-ordered SELECT statements. `display_tuple_counts()` executes actual COUNT queries. `display_query_results(columns, rows)` formats results without requiring a database connection. Read-only inspection operations use `ro` connections. The display provides headers even for zero-row results. See [DEMO](../DEMO.md) §§4–6 and [queries](../queries/queries.md) §8 for the actual contents queries.

### 7.4. Verification boundaries

`PRAGMA integrity_check` and `PRAGMA foreign_key_check` can assist verification, but do not establish comprehensive compliance with custom trigger rules. In particular, ordinary database integrity checks alone cannot establish the correctness of dynamic DOB and rental overlap behavior. The verification suite exercises these requirements directly, and the RTM records the mappings.

## 8. Database path management

### 8.1. Default location

```python
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "reliable_rentals.db"
```

`database.py` resides directly within `src/`, so the default database path is independent of the current working directory. Static SQL files are likewise located using `SQL_DIR = PROJECT_ROOT / "sql"` in `create_schema.py`.

### 8.2. Explicit overrides and test isolation

Database access functions accept a `db_path` argument, enabling independent databases without global configuration or source modification. Tests use temporary database locations and clean up their resources. They do not implicitly modify the default demonstration database.

### 8.3. File creation and directory management

Only explicitly creation-capable `rwc` connections can create a nonexistent database. `rw` and `ro` reject a missing database file. Missing parent directories are not automatically created; inaccessible paths and file errors propagate. No fallback database identity is selected.

### 8.4. Version control

Generated database files and their SQLite journal, WAL and shared-memory companion files are intended to be excluded from Git by `.gitignore`. Source SQL, Python, documentation and actual report screenshots are submission materials. The database is reproducible from source, not the authoritative source itself. The `.gitignore` file and repository contents are checked during submission preparation.

## 9. Module responsibilities

| Module | Responsibility |
|---|---|
| `database.py` | Paths, connection setup and shared transaction infrastructure |
| `create_schema.py` | Atomic schema creation and deletion |
| `populate_database.py` | Atomic predetermined sample insertion |
| `queries.py` | Five required embedded retrieval queries |
| `inspection.py` | Read-only metadata and contents retrieval; result presentation |
| `demo.py` | Demonstration coordination and screenshot preparation |

Shared database infrastructure depends on none of the higher-level operational modules. The design avoids circular imports, unnecessary abstractions, an ORM and globally maintained connections.

## Conclusion

The architecture implements explicit ownership, predictable database identity, atomic individual schema and population operations, and native exception propagation. Creation and deletion remain independent, while demonstration orchestration coordinates reset and inspection. Production migration, recovery, persistent demonstration data and advanced concurrency are outside scope.

## Technical references

- Python, [sqlite3](https://docs.python.org/3/library/sqlite3.html) and [contextlib](https://docs.python.org/3/library/contextlib.html).
- SQLite, [Transactions](https://www.sqlite.org/lang_transaction.html), [URI filenames](https://www.sqlite.org/uri.html), [PRAGMA statements](https://www.sqlite.org/pragma.html), and [Schema table](https://www.sqlite.org/schematab.html).
