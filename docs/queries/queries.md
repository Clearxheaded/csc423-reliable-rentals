# Embedded SQL Queries

## Introduction

Part 3 requires the five retrieval transactions developed in Part 2.C to be implemented using embedded SQL. The executable statements reside in `src/queries.py` as `QUERY_1` through `QUERY_5` and are called by the corresponding Python functions. They retain the five questions and their original order. Schema definitions remain in the separate SQL files; these retrieval operations are embedded directly in Python.

The examples below give the actual statements and the results observed in the local demonstration on December 6, 2026. Expected output is conditional on the defined sample records and, for Queries 2 and 4, the current UTC date. See [POP](../population/POP.md) for the data and [UIDD](../schema/UIDD.md) §12 for the history policy.

## 1. Query 1 — What vehicles are currently located at a specific outlet?

**Python interface:** `vehicles_at_outlet(outlet_number, db_path=DB_PATH)`  
**Relations:** Outlet and Vehicle.

Join the outlet to its assigned vehicles by `outletNumber` and select the specified outlet. Return registration, make and model together with the outlet identifier. The result represents current recorded outlet assignment, not independently verified physical presence or rental availability.

```sql
SELECT o.outletNumber, v.registrationNumber, v.make, v.model
FROM Outlet AS o
JOIN Vehicle AS v ON v.outletNumber = o.outletNumber
WHERE o.outletNumber = ?
ORDER BY v.registrationNumber;
```

Demonstration parameter: `O001`.

| outletNumber | registrationNumber | make | model |
|---|---|---|---|
| O001 | V001 | Toyota | Corolla |
| O001 | V002 | Honda | Civic |

## 2. Query 2 — What vehicles has a particular client rented before?

**Python interface:** `client_hire_agreements(client_number, db_path=DB_PATH)`  
**Relations:** Client, HireAgreement and Vehicle.

Follow the client identifier through HireAgreement to Vehicle. Return one row per qualifying agreement, including its identity, vehicle details, dates and mileage. Include only agreements with an intended start strictly before the current UTC date. Do not collapse repeated agreements for the same vehicle or claim actual commencement/completion. H006 is excluded because its intended start is in the future. The date policy is explained in §6.

```sql
SELECT h.hireNumber, c.clientNumber, v.registrationNumber, v.make, v.model,
       h.hireStartDate, h.hireEndDate, h.mileageBeforeHire, h.mileageAfterHire
FROM Client AS c
JOIN HireAgreement AS h ON h.clientNumber = c.clientNumber
JOIN Vehicle AS v ON v.registrationNumber = h.registrationNumber
WHERE c.clientNumber = ?
  AND h.hireStartDate < date('now')
ORDER BY h.hireStartDate, h.hireNumber;
```

Demonstration parameter: `C001`.

| hireNumber | clientNumber | registrationNumber | make | model | hireStartDate | hireEndDate | mileageBeforeHire | mileageAfterHire |
|---|---|---|---|---|---|---|---:|---:|
| H001 | C001 | V001 | Toyota | Corolla | 2025-01-10 | 2025-01-13 | 31000 | 31300 |
| H003 | C001 | V002 | Honda | Civic | 2025-02-01 | 2025-02-05 | 20000 | 20400 |

## 3. Query 3 — Which employees work at a particular outlet?

**Python interface:** `staff_at_outlet(outlet_number, db_path=DB_PATH)`  
**Relations:** Outlet and Staff.

Join the outlet to its assigned staff by `outletNumber`. Retrieve the staff identifier, name and job title for each employee assigned to the specified outlet, together with the outlet identifier.

```sql
SELECT o.outletNumber, s.staffNumber, s.firstName, s.lastName, s.jobTitle
FROM Outlet AS o
JOIN Staff AS s ON s.outletNumber = o.outletNumber
WHERE o.outletNumber = ?
ORDER BY s.staffNumber;
```

Demonstration parameter: `O001`.

| outletNumber | staffNumber | firstName | lastName | jobTitle |
|---|---|---|---|---|
| O001 | S001 | Eva | Cruz | Manager |
| O001 | S002 | Ian | Cole | Agent |

## 4. Query 4 — Which clients have rented a specific vehicle?

**Python interface:** `vehicle_hire_agreements(registration_number, db_path=DB_PATH)`  
**Relations:** Vehicle, HireAgreement and Client.

Follow the specified vehicle through HireAgreement to Client. Return one row per qualifying agreement, showing its identity, client name and identifier, dates and mileage. The same temporal policy as Query 2 applies. H006 is excluded as future-scheduled. Client names reflect the current Client relation, not a historical snapshot. No DISTINCT is used because multiple qualifying agreements with one client are meaningful.

```sql
SELECT h.hireNumber, v.registrationNumber, c.clientNumber,
       c.firstName, c.lastName, h.hireStartDate, h.hireEndDate,
       h.mileageBeforeHire, h.mileageAfterHire
FROM Vehicle AS v
JOIN HireAgreement AS h ON h.registrationNumber = v.registrationNumber
JOIN Client AS c ON c.clientNumber = h.clientNumber
WHERE v.registrationNumber = ?
  AND h.hireStartDate < date('now')
ORDER BY h.hireStartDate, h.hireNumber;
```

Demonstration parameter: `V001`.

| hireNumber | registrationNumber | clientNumber | firstName | lastName | hireStartDate | hireEndDate | mileageBeforeHire | mileageAfterHire |
|---|---|---|---|---|---|---|---:|---:|
| H001 | V001 | C001 | Ana | Diaz | 2025-01-10 | 2025-01-13 | 31000 | 31300 |
| H002 | V001 | C002 | Leo | Park | 2025-01-14 | 2025-01-17 | 31300 | 31750 |

## 5. Query 5 — What is the daily rental rate for a specific vehicle?

**Python interface:** `daily_rental_rate(registration_number, db_path=DB_PATH)`  
**Relations:** Vehicle.

Select the uniquely identified vehicle and retrieve its registration number, make, model and current daily hire rate. No join is required. The result contains at most one row because registration number is a primary key. The model does not store historical rental prices or establish a currency.

```sql
SELECT registrationNumber, make, model, dailyHireRate
FROM Vehicle
WHERE registrationNumber = ?
ORDER BY registrationNumber;
```

Demonstration parameter: `V001`.

| registrationNumber | make | model | dailyHireRate |
|---|---|---|---:|
| V001 | Toyota | Corolla | 45.0 |

## 6. Temporal interpretation of rental history

Part 2 asks about previous rental events, while its model stores intended dates and optional return mileage rather than actual commencement and completion status. The final adopted interpretation in UIDD §12 approximates historical rentals with the predicate:

```sql
AND h.hireStartDate < date('now')
```

This applies identically to Queries 2 and 4. Intended starts today (UTC) or later are excluded. Earlier intended starts are included whether their end date is past or future and whether their return mileage is NULL or present. This intentionally avoids using return mileage as a definitive completion indicator or intended end date as proof of actual completion. It can include unfulfilled agreements and exclude actual rentals that started earlier today. One row represents one qualifying agreement; it is not a verified completed event. The demonstration explicitly presents this limitation. The future record H006 remains in the database and is subject to the same integrity constraints as other agreements. Query results change as the UTC date advances.

## 7. Embedded execution and result semantics

The five public functions use the common `_retrieve()` helper in `src/queries.py`:

```python
def _retrieve(sql, parameter, db_path):
    with closing(get_connection(db_path, mode="ro")) as conn:
        cursor = conn.execute(sql, (parameter,))
        columns = tuple(item[0] for item in cursor.description)
        return columns, cursor.fetchall()
```

The SQL statements are fixed, and values are bound using the single `?` placeholder. User-supplied parameter text is not inserted into SQL source, so quotes and other punctuation are handled as data. The one-element tuple `(parameter,)` is the parameter sequence. The configured connection has foreign key enforcement enabled and is opened read-only. Its result rows and column names are materialized before it is closed; the caller receives `(columns, rows)` rather than an open cursor or connection. Errors propagate according to DML §6.

All five statements have explicit `ORDER BY` clauses; the history queries use the intended start date followed by the unique hire identifier. Case-insensitive identifier lookup follows the stored `NOCASE` collation. A nonexistent identifier, or an existing parent with no matching qualifying child rows, yields an empty result with column names retained. The queries do not distinguish those two empty-result causes. No modification, automatic normalization of stored identifiers, or SQL injection via interpolated values is required. The retrieval API does not independently prove an input is a valid stored identifier; it selects matching rows.

## 8. Table contents and count queries

The assignment also requires the corresponding queries used to show table contents to be included in code. `src/inspection.py` defines the actual SELECT statements in `TABLE_QUERIES`:

```sql
SELECT * FROM Outlet ORDER BY outletNumber;
SELECT * FROM Vehicle ORDER BY registrationNumber;
SELECT * FROM Client ORDER BY clientNumber;
SELECT * FROM HireAgreement ORDER BY hireNumber;
SELECT * FROM Staff ORDER BY staffNumber;
```

Every table is shown in primary-key order. These five statements are separate from the five required business retrieval queries and are executed before and after population. The same inspection module constructs count statements from the fixed managed-table names:

```sql
SELECT COUNT(*) FROM "Outlet";
SELECT COUNT(*) FROM "Vehicle";
SELECT COUNT(*) FROM "Client";
SELECT COUNT(*) FROM "HireAgreement";
SELECT COUNT(*) FROM "Staff";
```

The count queries provide the actual per-relation counts and the total. The demo prints the contents SQL and its result, including column headings when no rows exist. Schema metadata queries are documented in DML §7. The SQL statements are part of the submitted implementation rather than instructions for a separate manual inspection.

## 9. Verification and submission evidence

The query suite verifies exact expected rows independently of the implemented SQL for each of the five existing identifiers in the corresponding search domain, including lowercase lookup variants. It also verifies nonexistent identifiers, empty results, parameter handling, and historical date/mileage boundaries. Tests establish representative behavior; they do not prove correctness for all database states. The detailed implementation and test mapping is in [the RTM](../schema/traceability.md).

The full demonstration presents all five executed SQL statements, bound parameters and returned rows. Screenshot mode presents each result separately under the intended paths `REPORTS/screenshots/queries/query1.png` through `query5.png`. The screenshots remain to be collected for the final submission. See [DEMO](../DEMO.md) §5.
