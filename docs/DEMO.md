# Demonstration Design (DEMO)

## 1. Purpose

The demonstration provides a reproducible mechanism for executing and presenting the three technical requirements of Part 3: schema creation, population of all relations and execution of the five required embedded SQL queries. It also prepares the evidence required by the assignment's screenshot instruction. Every presented database result is retrieved by the implementation, rather than being a prewritten result or a manually executed SQL exercise prepared separately for the report.

## 2. Reproducibility and state management

The database is a reproducible product of the submitted source code, not a persistent operational resource. The demonstration explicitly resets the managed schema on every run. If the database exists, `drop_schema()` is followed by `create_schema()`; otherwise only creation is required. This destroys existing records in the managed relations. The individual creation and population functions do not implicitly reset data. The reset and subsequent operations are separate transactions (DML §§3–5).

The sample records and demonstration input parameters are predetermined. Query results are explicitly ordered. The history queries depend on the current UTC calendar date, so deterministic input data does not imply permanently time-invariant results (UIDD §12). The demonstration assumes no concurrent external modification of its database. Generated database files are not intended for version control.

## 3. Execution modes

Run from the repository root using a compatible Python and SQLite installation; no third-party packages are necessary.

| Command | Responsibility |
|---|---|
| `python3 -m src.demo` | Full uninterrupted demonstration |
| `python3 -m src.demo --stage schema` | Schema creation and inspection |
| `python3 -m src.demo --stage population` | Population and contents inspection |
| `python3 -m src.demo --stage queries` | Execution of all five required queries |
| `python3 -m src.demo --screenshots` | Full interactive screenshot preparation |
| `python3 -m src.demo --stage schema --screenshots` | Example of a stage combined with screenshot mode |

All modes reset the database first. Schema-only mode leaves the managed relations empty. Population-only and queries-only modes create and populate them before presenting the requested stage. The default `--stage all` executes each stage in sequence, populating only once. `argparse` validates stage choices. The demo emits a success message after completion, and exit statuses are described in DML §6.

## 4. Demonstration stages

### 4.1. Schema creation

The coordinator resets the managed schema and displays actual stored metadata. Five tables, six validation triggers and six implicit indexes are expected. The full demonstration uses `display_schema(compact=False)` to present the SQL definitions and the detailed column, foreign key and index metadata.

Screenshot mode uses `display_schema(compact=True)`. The compact layout reports types (`T` = TEXT, `I` = INTEGER, `R` = REAL), nullability (`!` = mandatory, `?` = nullable), PK/AK/FK designations, foreign key targets and their update/delete actions, and trigger names and associated relations. The metadata is derived from SQLite introspection, not hard-coded assertions about the intended schema. Complete CHECK expressions and trigger bodies are available in the full display and the SQL source; they are not duplicated in the compact view.

The empty-relations section executes actual COUNT and contents queries for all five relations, displaying zero tuple counts, attribute headings and zero-row results. It establishes the starting state before population.

### 4.2. Database population

`populate_database()` inserts the predetermined records atomically. The demo displays actual tuple counts and the full contents of each relation, with SQL SELECT statements and ordered results. Each relation contains at least five tuples; the defined data contains 26 tuples in total (five per relation except six hire agreements). See [POP](population/POP.md).

### 4.3. Embedded SQL queries

The demo invokes the five functions in `queries.py` in the original order of Part 2.C, printing the actual SQL, the bound parameter value, column headings and result rows. The two history queries explicitly qualify results as past intended starts rather than verified actual commencement or completion. See [queries](queries/queries.md) for the statements and expected results.

## 5. Screenshot collection

The assignment requires screenshots of database contents for each implementation portion and corresponding contents queries in the code. Screenshot mode prepares sections sequentially. For each section `src/demo.py` clears the terminal with ANSI escape sequences, displays the relevant evidence, prints the intended relative screenshot path, and pauses for Enter. The program does not capture or write an image file; the operator captures it manually before advancing. On macOS, a region or window capture can be made with the native screenshot shortcut. Full-screen use or a smaller terminal font may be needed for wide relations. Approximately 140 columns are recommended as a starting point; actual visibility depends on terminal dimensions and font size.

### 5.1. Demonstration screenshot inventory

| Stage | Evidence | Path relative to repository root |
|---|---|---|
| Schema | Structure, keys and trigger names | `REPORTS/screenshots/schema/structure.png` |
| Schema | Empty relations and headings | `REPORTS/screenshots/schema/empty_relations.png` |
| Population | Tuple counts | `REPORTS/screenshots/population/tuple_counts.png` |
| Population | Outlet contents | `REPORTS/screenshots/population/outlet.png` |
| Population | Vehicle contents | `REPORTS/screenshots/population/vehicle.png` |
| Population | Client contents | `REPORTS/screenshots/population/client.png` |
| Population | HireAgreement contents | `REPORTS/screenshots/population/hire_agreement.png` |
| Population | Staff contents | `REPORTS/screenshots/population/staff.png` |
| Queries | Transaction 1 | `REPORTS/screenshots/queries/query1.png` |
| Queries | Transaction 2 | `REPORTS/screenshots/queries/query2.png` |
| Queries | Transaction 3 | `REPORTS/screenshots/queries/query3.png` |
| Queries | Transaction 4 | `REPORTS/screenshots/queries/query4.png` |
| Queries | Transaction 5 | `REPORTS/screenshots/queries/query5.png` |

There are thirteen demonstration sections and prompts: two for schema, six for population and five for queries. All thirteen original screenshots were captured. The compact schema screenshot is supplemented by nine terminal-style source renderings in `REPORTS/screenshots/schema/`: `structure_verbatim_schema_01.png` through `structure_verbatim_schema_07.png` reproduce `sql/schema.sql`, and `structure_verbatim_triggers_01.png` through `structure_verbatim_triggers_02.png` reproduce `sql/triggers.sql`. These images show the verbatim SQL source, not additional captures of program execution. They do not introduce new prompts.

### 5.2. Screenshot storage and submission

All 22 evidence images reside under `REPORTS/screenshots/`, not under `docs/`. The final report includes the thirteen original demonstration screenshots as Figures 1–13 and the nine supplemental SQL-source images as Figures 1a–1i, immediately after the compact schema view. The original screenshots and their paths remain unchanged.

## 6. Database inspection

Inspection is centralized in `src/inspection.py`. Its responsibilities are schema introspection, table contents retrieval, tuple counts and common result presentation. The explicit SQL statements are in `TABLE_QUERIES`, `COUNT_QUERIES` and `SCHEMA_QUERY`. The table contents queries are displayed along with their results. The five business retrieval statements remain in `src/queries.py`. The coordinator calls the appropriate functions without duplicating their SQL or maintaining independent sample results.

Tabular presentation derives column widths from headers and returned values. SQL NULL is displayed as `NULL`; nonprintable characters are escaped to keep the terminal presentation on one row and avoid control sequences. The layout does not truncate values or implement a responsive wrapping system for populated rows. Terminal width is an operator consideration. The compact schema and empty-relation modes wrap metadata and empty headings for more readable evidence.

## 7. Separation of responsibilities

| Component | Responsibility |
|---|---|
| `database.py` | Connection and transaction infrastructure |
| `create_schema.py` | Schema creation and deletion |
| `populate_database.py` | Predetermined data insertion |
| `queries.py` | Five required SQL transactions |
| `inspection.py` | Metadata and contents inspection; result presentation |
| `demo.py` | Reset, execution sequencing, parameters and screenshot prompts |
| `tests/` | Structural and behavioral verification |

## 8. Demonstration versus verification

The demonstration establishes that the implemented workflow executes and presents actual results. Tests separately verify requirements, including rejection of invalid data and behavior at boundaries. They are not automatically executed as part of the demonstration. Successful execution does not establish exhaustive correctness.

The complete uninterrupted demonstration was executed successfully on the local macOS environment (Python 3.9.6, SQLite 3.51.0, macOS 26.5.2). Its supplied terminal output showed the expected objects, 26 sample tuples and the expected five query results. The full suite also passed locally, as reported by the operator. Screenshot-mode prompts are covered separately by automated tests. The thirteen actual screenshots were captured and reviewed for legibility; the nine supplemental source renderings provide additional schema detail.

## 9. Scope limitations

Persistent operational data, interactive data entry, arbitrary SQL execution, graphical interfaces, automated screenshot capture, production deployment, migration and recovery are not required. No infrastructure for these tasks is added. The report shows the actual output of the implemented demonstration, supplements the compact schema view with verbatim SQL-source images, and identifies the history interpretation and other limitations where relevant.

## Conclusion

The coordinator provides a single command for reproducing the complete demonstration and a simple interactive mode for collecting required evidence. Its separation from ordinary schema and retrieval functions preserves explicit operational responsibilities while minimizing repetitive manual work.
