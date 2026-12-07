# Trigger Definition and SQL Mechanisms (TDSM)

## Introduction

Most integrity rules are enforced declaratively in `sql/schema.sql`. The remaining requirements depend on the current date or on other tuples. This document describes the six permanent validation triggers implemented in `sql/triggers.sql`, including their scope, timing, failure behavior and limitations.

## 1. Trigger inventory and responsibilities

| Trigger | Relation | Event | Responsibility |
|---|---|---|---|
| `trg_client_dob_insert` | Client | AFTER INSERT | Validate DOB relative to current date |
| `trg_client_dob_update` | Client | AFTER UPDATE OF dateOfBirth | Validate modified DOB |
| `trg_staff_dob_insert` | Staff | AFTER INSERT | Validate DOB relative to current date |
| `trg_staff_dob_update` | Staff | AFTER UPDATE OF dateOfBirth | Validate modified DOB |
| `trg_hire_overlap_insert` | HireAgreement | AFTER INSERT | Reject conflicting rental interval |
| `trg_hire_overlap_update` | HireAgreement | AFTER UPDATE OF registrationNumber, hireStartDate, hireEndDate | Reject conflicting resulting rental interval |

SQLite CHECK expressions cannot contain subqueries, and nondeterministic current-date functions cannot be used for general persisted CHECK validation. Triggers supply these two missing mechanisms. All six triggers validate state and raise an error on failure; they do not independently write, normalize or repair tuples. No DELETE trigger is necessary for these invariants.

## 2. AFTER versus BEFORE timing

The adopted policy validates the actual resulting row, rather than every proposed row before SQLite has resolved the operation. AFTER triggers run after the corresponding row operation but within the statement and transaction, not after commit. `RAISE(ABORT)` reverses the offending statement, so invalid resulting state is not retained.

BEFORE validation can impose restrictions on proposed changes that will not actually be stored. For example, `INSERT OR IGNORE` may skip a row because it conflicts with a key. A BEFORE trigger can reject its proposed contents even when the row would never be inserted. Similarly, a BEFORE overlap trigger can compare a proposed replacement against a tuple that `INSERT OR REPLACE` is about to remove. AFTER timing instead evaluates the surviving row against the resulting relation. It also avoids relying on undefined behavior of a BEFORE trigger that modifies or deletes its own target row.

The choice does not establish statement-final validation. SQLite triggers are row-level; each affected row is validated against the state visible at that point. Section 8 discusses the consequences.

## 3. Relevant UPDATE attributes

The DOB update triggers use `AFTER UPDATE OF dateOfBirth`, and the hire update trigger uses `AFTER UPDATE OF registrationNumber, hireStartDate, hireEndDate`. These attributes determine the respective invariants. Updating a name, mileage or other unrelated attribute cannot introduce a new DOB or overlap violation in an otherwise valid database.

`UPDATE OF` means that a named attribute appears in the UPDATE's target list, not necessarily that its value has changed. The trigger may therefore validate an unchanged value. SQLite historically permits nonexistent names in the `UPDATE OF` list without reporting an error; correct column names and behavioral tests for each relevant modification are important. No predicate suppressing validation on equal values is needed.

## 4. Date-of-birth validation

Part 2 requires a date of birth to be earlier than the current date. UIDD §5 chooses the current UTC calendar date and preserves DOB nullability. Static shape and calendar validity are enforced separately (SDSM §3). Canonical strings can therefore be compared lexicographically with `date('now')`.

The four triggers are:

```sql
CREATE TRIGGER IF NOT EXISTS trg_client_dob_insert
AFTER INSERT ON Client
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Client date of birth must precede the current date.');
END;

CREATE TRIGGER IF NOT EXISTS trg_client_dob_update
AFTER UPDATE OF dateOfBirth ON Client
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Client date of birth must precede the current date.');
END;

CREATE TRIGGER IF NOT EXISTS trg_staff_dob_insert
AFTER INSERT ON Staff
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Staff date of birth must precede the current date.');
END;

CREATE TRIGGER IF NOT EXISTS trg_staff_dob_update
AFTER UPDATE OF dateOfBirth ON Staff
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Staff date of birth must precede the current date.');
END;
```

An earlier valid date causes the WHEN condition to be false, whereas today or a future date causes it to be true. A NULL DOB makes the comparison NULL, so the trigger body does not run. This deliberately preserves optional data. No age range or DOB-to-employment-date rule is added. The current date is evaluated during execution; a normally advancing UTC date preserves validity of previously accepted dates. Clock rollback or an incorrectly configured system clock is outside the implementation's control.

## 5. Rental interval overlap validation

Part 2 prohibits a vehicle from having overlapping hire agreements. UIDD §§3–4 defines closed date intervals, including both endpoints and permitting equal start and end dates. With valid intervals A = `[a_start, a_end]` and B = `[b_start, b_end]`, they are disjoint exactly when:

```text
a_end < b_start OR a_start > b_end
```

Negating this condition yields:

```text
a_start <= b_end AND a_end >= b_start
```

The predicate handles partial overlap, complete containment, identical intervals and shared boundary dates. It applies only to agreements for the same vehicle. No restriction on a client simultaneously renting different vehicles is imposed, and no dates or mileage conditions exclude particular agreements from overlap validation. Query history filtering is a distinct retrieval policy, not a change to the overlap invariant.

The actual trigger definitions are:

```sql
CREATE TRIGGER IF NOT EXISTS trg_hire_overlap_insert
AFTER INSERT ON HireAgreement
FOR EACH ROW
WHEN EXISTS (
    SELECT 1 FROM HireAgreement
    WHERE registrationNumber = NEW.registrationNumber
      AND hireNumber <> NEW.hireNumber
      AND NEW.hireStartDate <= hireEndDate
      AND NEW.hireEndDate >= hireStartDate
)
BEGIN
    SELECT RAISE(ABORT, 'Vehicle hire agreements cannot overlap.');
END;

CREATE TRIGGER IF NOT EXISTS trg_hire_overlap_update
AFTER UPDATE OF registrationNumber, hireStartDate, hireEndDate ON HireAgreement
FOR EACH ROW
WHEN EXISTS (
    SELECT 1 FROM HireAgreement
    WHERE registrationNumber = NEW.registrationNumber
      AND hireNumber <> NEW.hireNumber
      AND NEW.hireStartDate <= hireEndDate
      AND NEW.hireEndDate >= hireStartDate
)
BEGIN
    SELECT RAISE(ABORT, 'Vehicle hire agreements cannot overlap.');
END;
```

The new row is present at AFTER timing. Without the self-exclusion condition it would satisfy the overlap predicate against itself. `EXISTS` is sufficient: a single conflicting agreement warrants rejection. All dates are mandatory canonical values, so interval comparisons cannot become unknown because of NULL dates.

For example, a rental from January 10 through January 13 and a rental beginning January 14 may coexist for one vehicle. A second rental beginning January 13 may not. The same dates are permitted for different vehicles.

## 6. Self-exclusion and simultaneous key changes

In a BEFORE UPDATE trigger, the old row would still be present and excluding its old primary key would be the appropriate strategy. Excluding `NEW.hireNumber` at that timing could incorrectly compare a row with its own old state when its key changes. With the chosen AFTER UPDATE timing, the resulting row has the new key; `hireNumber <> NEW.hireNumber` correctly excludes that row.

The INSERT and UPDATE triggers consequently use the same conflict predicate. Changing the agreement identifier together with the registration number or date attributes cannot bypass validation. Modifying only the agreement identifier preserves the same set of rental intervals and does not require revalidation. Uniqueness and the common identifier domain are enforced separately. Tests exercise self-exclusion and combinations of key and relevant-attribute changes.

## 7. Failure semantics and RAISE(ABORT)

SQLite's trigger `RAISE()` mechanism provides different failure actions. The adopted `RAISE(ABORT, message)` terminates the statement with a constraint error and reverses changes made by that statement, including changes to earlier rows of a multi-row statement. Changes made by previous successful statements in the same transaction are preserved. The caller may then decide whether to roll back the transaction.

| Alternative | Reason not adopted |
|---|---|
| `RAISE(FAIL, ...)` | Does not undo earlier changes in the failed statement and can leave the already-written invalid AFTER row in place |
| `RAISE(IGNORE)` | Abandons execution without rolling back preceding changes; unsuitable for rejecting an invalid resulting AFTER row |
| `RAISE(ROLLBACK, ...)` | Rolls back the active transaction, potentially undoing unrelated successful operations owned by the caller |
| `RAISE(ABORT, ...)` | Rejects the offending statement while preserving caller control of transaction scope |

Static messages identify the violated business rule, with identical messages for insert and update variants. Python reports the constraint error as `sqlite3.IntegrityError`. Tests verify the relevant diagnostic and check the resulting state, not just the fact that an exception was raised.

Managed population and schema operations separately roll back their entire transaction on failure (DML §5 and POP §4). This application-level policy is distinct from the trigger's statement-level behavior.

## 8. Row-level validation, intermediate states and concurrency

SQLite has row-level, not general statement-level, triggers. A multi-row operation may create a temporary overlap at an intermediate row even if the intended final set of rows would be nonoverlapping. For example, directly swapping two intervals with a single UPDATE can fail when its first resulting row conflicts with the second row before it is updated. The implementation rejects such invalid intermediate states. It does not support arbitrary coordinated rearrangements requiring temporarily invalid rental state, nor does it provide a temporary constraint-deferral facility for the overlap rule.

The overlap check is part of the write statement inside SQLite, rather than a separate application-side query followed later by a write. An application-side precheck could race with another writer. SQLite serializes writes; competing writes cannot independently commit overlapping valid-looking states under ordinary enforced operation against the same database. Lock contention or stale snapshots may instead produce errors. No advanced transaction scheduling, busy retry strategy or concurrency benchmarking is implemented.

Triggers do not retroactively validate preexisting rows when created. Their correctness argument assumes a valid initial database and that constraints/triggers remain enabled and installed. No explicit workload-specific indexes are introduced (SDSM §11). Validation overhead is acceptable for the small demonstration but not characterized for production scale.

## 9. Application conflict policy and alternative SQL operations

The implementation generates ordinary SQL INSERT statements and uses the default ABORT conflict policy. It does not generate `OR FAIL`, `OR IGNORE`, `OR REPLACE`, `OR ROLLBACK` or UPSERT operations in its population or retrieval modules. These alternatives are not prohibited by a SQL parser or a special database-access architecture; direct SQLite clients may use them.

Declarative constraint conflict policies can alter how a row is handled: FAIL can preserve earlier statement changes and IGNORE can skip a conflicting row. AFTER INSERT validation runs only for a row actually inserted. An explicit `RAISE(ABORT)` in a trigger is a statement-aborting error even if the outer operation uses an alternative conflict clause. This distinction separates preservation of the stated trigger invariants from promises about the atomicity of arbitrary client SQL. The tests include ignored operations and alternative conflict modes to verify relevant trigger behavior; they do not claim to verify every possible external SQL program.

UPSERT resolves uniqueness conflicts by selecting an insertion, an update or no operation as appropriate; validation applies to the actual operation and relevant updated columns. The application does not need UPSERT for the defined demonstration.

## 10. REPLACE and historical records

`INSERT OR REPLACE` can implicitly delete a conflicting row before inserting its replacement when a PRIMARY KEY or UNIQUE conflict occurs. Parent deletion restrictions still apply: a referenced client, vehicle or outlet cannot be removed by replacement merely because the new row would restore the same key. The deletion conflicts with the existing mandatory references and `ON DELETE RESTRICT` policy. The Client alternate key can also trigger a replacement attempt, so it is included in verification.

Hire agreements have no dependent relations in this model. Replacing a hire agreement is permitted if the resulting row satisfies all constraints and triggers; AFTER validation compares against the surviving set of rows and excludes the resulting row itself. If replacement introduces overlap, `RAISE(ABORT)` reverses the statement, including the implicit deletion, restoring the prior agreement. This matches the permissive historical preservation policy in UIDD §10 rather than imposing immutability through trigger behavior.

## 11. Foreign key cascades and recursive trigger configuration

Parent identifier modifications use `ON UPDATE CASCADE`. A change to a vehicle registration number propagates to associated hire agreements, invoking relevant update validation. Since the parent key is unique, an ordinary successful update cannot merge two existing vehicles with distinct sets of agreements. The date intervals of the reassigned agreements are unchanged and their vehicle identity is consistently renamed.

SQLite foreign key actions are not disabled by turning `recursive_triggers` off. Relevant cascades and validation are exercised with both settings. The implementation does not require recursive validation: these triggers perform only a conditional `RAISE()` and do not themselves issue table-modifying statements. No additional PRAGMA is set for recursive triggers; foreign key enforcement itself remains required as documented in SDSM §10 and DML §1.

## 12. Trigger persistence and lifecycle

The triggers are permanent schema objects, not TEMP triggers. All definitions use `IF NOT EXISTS`; repeated creation does not duplicate them but does not replace incompatible definitions. Trigger creation follows table creation and is part of the same transaction. Dropping an associated table automatically removes its triggers, so `sql/drop_schema.sql` does not redundantly issue six DROP TRIGGER statements.

Inspection obtains trigger names and stored definitions from `sqlite_schema` (historical alias `sqlite_master`). Full demonstration mode displays the actual definitions; compact screenshot mode displays the trigger names and associated tables. Inspection does not independently establish behavioral correctness.

## 13. Coverage argument and assumptions

Given a valid initial database, the static constraints and the six triggers jointly preserve the intended invariants under the supported operations:

- For DOB, a new row or an update of its DOB is validated against the current UTC date, provided it is non-null. Other attribute updates do not affect the DOB. Deletion cannot introduce an invalid DOB; normally advancing time preserves previously accepted dates.
- For overlap, any new conflict must involve a newly inserted row or a row whose vehicle association or interval changed. The two AFTER triggers check precisely those operations against other surviving agreements. A key-only or unrelated update does not create a new interval conflict; deletion removes intervals and cannot introduce a conflict. Parent key changes are subject to uniqueness and cascades.
- Failed validation reverses the statement, preserving the invariant under ordinary constraint enforcement. NULL cases and static domains are handled by declarative constraints and WHEN semantics, rather than duplicated in the triggers.

Each trigger has a distinct relation/event responsibility. There are no redundant mutating triggers. This is a coverage argument relative to the stated assumptions, not an unconditional proof over arbitrary clock changes, corrupted databases, disabled constraints or external code. Representative verification is mapped in [the RTM](traceability.md).

## Technical references

- SQLite, [CREATE TRIGGER and RAISE](https://www.sqlite.org/lang_createtrigger.html).
- SQLite, [ON CONFLICT](https://www.sqlite.org/lang_conflict.html).
- SQLite, [UPSERT](https://www.sqlite.org/lang_upsert.html).
- SQLite, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html).
- SQLite, [Isolation](https://www.sqlite.org/isolation.html).
- SQLite, [PRAGMA statements](https://www.sqlite.org/pragma.html).
