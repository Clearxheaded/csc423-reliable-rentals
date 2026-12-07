# Database Population (POP)

## 1. Assignment requirement and dataset composition

Part 3 requires at least five tuples for each relation. Part 2 defines the logical schema and constraints, but does not prescribe a particular sample dataset. The implementation uses fixed fictional demonstration records selected to satisfy the constraints and produce meaningful results for the five required queries. Values are defined in `src/populate_database.py`, not in a committed database file.

| Relation | Seed constant | Tuple count | Primary key values |
|---|---|---:|---|
| Outlet | `OUTLETS` | 5 | O001–O005 |
| Client | `CLIENTS` | 5 | C001–C005 |
| Vehicle | `VEHICLES` | 5 | V001–V005 |
| Staff | `STAFF` | 5 | S001–S005 |
| HireAgreement | `HIRE_AGREEMENTS` | 6 | H001–H006 |
| **Total** | | **26** | |

All names, identifiers, addresses and contact numbers are demonstration data. The source constants are the authoritative complete dataset. No random generation, user input or external data source is required.

## 2. Data selection and relationships

The data demonstrates more than the minimum tuple count. O001 has two vehicles (V001 and V002) and two employees (S001 and S002), while O002–O004 each have one vehicle and one employee. O005 has neither. This demonstrates one-to-many associations and the absence of a minimum number of children per outlet. C005 has no hire agreements; V005 has none. The population includes optional missing values (e.g. O005's phone and fax, C004's address and DOB, and S003's address, phone and DOB), valid leap-day DOB C003 (`1996-02-29`), and all three staff sex codes. The data does not attempt to exercise every invalid input: negative and boundary verification uses independent test fixtures.

### 2.1. Outlet assignments and rate variation

| Vehicle | Make | Model | Outlet | Daily hire rate |
|---|---|---|---|---:|
| V001 | Toyota | Corolla | O001 | 45.0 |
| V002 | Honda | Civic | O001 | 50.0 |
| V003 | Ford | Escape | O002 | 65.0 |
| V004 | Mazda | CX-5 | O003 | 70.0 |
| V005 | Kia | Soul | O004 | 42.0 |

These assignments and varied rates allow both multiple matching results and different individual rates to be demonstrated. Staff similarly have varied job titles (Manager, Agent and Technician) and different outlets. All identifiers conform to the adopted uppercase domain.

### 2.2. Hire agreements

| Hire | Client | Vehicle | Intended start | Intended end | Before | After |
|---|---|---|---|---|---:|---:|
| H001 | C001 | V001 | 2025-01-10 | 2025-01-13 | 31000 | 31300 |
| H002 | C002 | V001 | 2025-01-14 | 2025-01-17 | 31300 | 31750 |
| H003 | C001 | V002 | 2025-02-01 | 2025-02-05 | 20000 | 20400 |
| H004 | C003 | V003 | 2025-02-01 | 2025-02-02 | 27000 | 27100 |
| H005 | C004 | V004 | 2025-03-01 | 2025-03-01 | 18000 | NULL |
| H006 | C001 | V001 | 2099-04-01 | 2099-04-03 | 32500 | NULL |

H001 and H002 demonstrate consecutive, nonoverlapping closed intervals for the same vehicle. H003 and H004 demonstrate that different vehicles may have overlapping rental dates. H005 demonstrates same-day rental and optional return mileage; its absent mileage does not establish that the rental actually occurred. H006 provides an explicitly future scheduled agreement as of the demonstration date, allowing the history filter to be distinguished from unrestricted association retrieval. It remains stored and subject to overlap prevention even though it is excluded from the current history results. Its eventual eligibility changes as the UTC calendar date advances.

No additional fields, relations or lifecycle status indicators are introduced. The sample data illustrates the existing model rather than implying that every possible association or operational policy has been specified.

## 3. Referential dependencies and insertion mechanism

`INSERT_BATCHES` associates parameterized SQL statements with the fixed record sequences. The insertion order is Outlet → Client → Vehicle → Staff → HireAgreement. This places each parent relation's records before dependent records. Foreign key enforcement is enabled, and all table checks and triggers remain active throughout insertion.

Each INSERT explicitly lists its target columns rather than relying on physical column order. For example:

```sql
INSERT INTO Outlet (outletNumber, address, phoneNumber, faxNumber)
VALUES (?, ?, ?, ?);
```

The module uses Python `executemany()` to bind the values for each batch. Python `None` represents SQL NULL. No SQL values are assembled by string interpolation. Every relation has its own statement and corresponding constant sequence in the source.

## 4. Transaction management

`populate_database(db_path=DB_PATH) -> None` acquires an existing database in read/write mode, inserts all batches in one explicit transaction and closes its connection. The actual implementation is:

```python
def populate_database(db_path=DB_PATH) -> None:
    with closing(get_connection(db_path, mode="rw")) as conn:
        conn.execute("BEGIN;")
        try:
            for sql, records in INSERT_BATCHES:
                conn.executemany(sql, records)
            conn.execute("COMMIT;")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
```

A failure rolls back all modifications from the current population attempt, not just the failed batch. The function does not create a missing database, create the schema, delete existing records, ignore conflicts or replace duplicate tuples. Calling it again on the already populated demonstration database fails on duplicate keys and leaves the previously committed records intact. The demo explicitly resets the schema before invoking it, yielding the defined dataset on each successful run (DML §5, DEMO §2).

## 5. Query demonstration

| Query | Demonstration parameter | Expected result as of December 6, 2026 |
|---|---|---|
| 1. Vehicles assigned to an outlet | O001 | V001, V002 |
| 2. Client rental history | C001 | H001 (V001), H003 (V002); H006 excluded |
| 3. Staff at an outlet | O001 | S001, S002 |
| 4. Vehicle rental history | V001 | H001 (C001), H002 (C002); H006 excluded |
| 5. Daily hire rate | V001 | 45.0 |

The results were observed in the user's successful local demonstration output. Query 2 and Query 4 select past intended starts, not verified completed rentals. See [UIDD §12](../schema/UIDD.md) and [query documentation](../queries/queries.md).

## 6. Population evidence and verification

The Stage 2 demonstration displays live counts followed by each complete relation and its corresponding ordered SELECT statement. The counts observed locally were 5, 5, 5, 6 and 5 in display order (Outlet, Vehicle, Client, HireAgreement, Staff), totaling 26. The verification suite separately checks the sample counts, integrity, transaction rollback and repeated population behavior; see the [RTM](../schema/traceability.md).

The intended report evidence comprises the tuple-count screenshot and the five populated-relation screenshots under `REPORTS/screenshots/population/`, as specified in [DEMO](../DEMO.md) §5. Actual screenshots are to be captured separately. This document explains the dataset and population mechanism without duplicating the complete row listing already available from source and the demonstration.
