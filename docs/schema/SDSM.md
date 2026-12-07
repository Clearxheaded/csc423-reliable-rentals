# Schema Definition and SQL Mechanisms (SDSM)

## Introduction

The declarative schema in `sql/schema.sql` implements the five relations established in Part 2. This document explains the SQLite mechanisms used to enforce the identified structural, attribute-domain and interattribute requirements. It is complemented by [UIDD](UIDD.md), which establishes the interpretation of unspecified requirements, and [TDSM](TDSM.md), which explains the nondeclarative validation mechanisms.

## 1. General schema mechanisms

| Mechanism | Responsibility |
|---|---|
| `CREATE TABLE IF NOT EXISTS` | Establish missing relation definitions |
| `PRIMARY KEY` | Designated tuple identity and uniqueness |
| `UNIQUE` | Alternate-key uniqueness |
| `NOT NULL` | Mandatory attributes |
| `FOREIGN KEY` | Existence of referenced tuples |
| `ON DELETE RESTRICT` | Prevent removal of a referenced parent |
| `ON UPDATE CASCADE` | Propagate parent identifier modifications |
| `STRICT` | Enforce declared stored data types |
| Named `CHECK` | Attribute-domain and interattribute restrictions |
| `COLLATE NOCASE` | ASCII case-insensitive identifier comparison |
| Triggers | Dynamic DOB validation and cross-tuple overlap prevention |

The relation definitions preserve the logical model rather than duplicating client, vehicle or outlet descriptions in dependent relations. All five designated primary keys are `TEXT NOT NULL PRIMARY KEY`, and `Client.drivingLicenseNumber` is `TEXT NOT NULL UNIQUE`. Explicit `NOT NULL` states mandatory key semantics directly. The four foreign key columns are mandatory and use the referential actions defined in UIDD §6.

### 1.1. Schema inventory

In the following table, `!` denotes mandatory, `?` optional; PK, AK and FK denote primary, alternate and foreign keys. All identifiers have `NOCASE` collation. Ordinary text, dates and codes use SQLite's default binary collation.

| Relation | Attributes (declared type and nullability) |
|---|---|
| Outlet | `outletNumber TEXT ! PK`, `address TEXT !`, `phoneNumber TEXT ?`, `faxNumber TEXT ?` |
| Vehicle | `registrationNumber TEXT ! PK`, `model TEXT !`, `make TEXT !`, `engineSize REAL ?`, `capacity INTEGER ?`, `currentMileage INTEGER ?`, `dailyHireRate REAL !`, `outletNumber TEXT ! FK` |
| Client | `clientNumber TEXT ! PK`, `firstName TEXT !`, `lastName TEXT !`, `homeAddress TEXT ?`, `phoneNumber TEXT ?`, `dateOfBirth TEXT ?`, `drivingLicenseNumber TEXT ! AK` |
| HireAgreement | `hireNumber TEXT ! PK`, `clientNumber TEXT ! FK`, `registrationNumber TEXT ! FK`, `hireStartDate TEXT !`, `hireEndDate TEXT !`, `mileageBeforeHire INTEGER !`, `mileageAfterHire INTEGER ?` |
| Staff | `staffNumber TEXT ! PK`, `firstName TEXT !`, `lastName TEXT !`, `homeAddress TEXT ?`, `homePhoneNumber TEXT ?`, `dateOfBirth TEXT ?`, `sex TEXT !`, `dateJoined TEXT ?`, `jobTitle TEXT !`, `salary REAL ?`, `outletNumber TEXT ! FK` |

There are 37 attributes in five relations. Foreign key relationships are:

| Referencing attribute | Referenced attribute |
|---|---|
| `Vehicle.outletNumber` | `Outlet.outletNumber` |
| `Staff.outletNumber` | `Outlet.outletNumber` |
| `HireAgreement.clientNumber` | `Client.clientNumber` |
| `HireAgreement.registrationNumber` | `Vehicle.registrationNumber` |

Each references exactly one parent because the referencing attribute is mandatory and the referenced attribute is unique. A parent can have zero or many referencing tuples; no additional existence rule on parents is imposed.

### 1.2. Creation semantics

`IF NOT EXISTS` makes repeated creation non-destructive, but does not reconcile an incompatible preexisting definition or repair existing invalid data. Creation and deletion are independent operations, and migration is outside scope. See DML §§3–5 for transaction boundaries.

## 2. STRICT storage types and numerical domains

### 2.1. Storage classes and affinity

Ordinary SQLite tables use flexible typing and column affinity; for example, an ordinary `INTEGER` column may retain nonnumeric text that cannot be converted. The declaration alone would therefore not guarantee the intended stored type. All five relations use the `STRICT` table option, introduced in SQLite 3.37.0.

The schema uses `TEXT`, `INTEGER` and `REAL`. `STRICT` rejects values that cannot be converted to the declared type without the conversion accepted by SQLite's strict typing rules. It does not require the caller to supply a value with the same Python type or lexical representation. For instance, a textual numeric input such as `'4'` can become the stored integer `4`. A real input with a fractional part that cannot be represented as an integer is rejected by an integer column.

### 2.2. Limits of conversion and precision

SQLite's conversions and numerical representation are not an exact validator of arbitrary raw input. For example, decimal text such as `'4.0000000000000001'` can round to `4` during numerical conversion; `'9007199254740993.0'` can round to `9007199254740992` when converted through binary floating point. These examples illustrate why the enforced invariant is the domain of the stored value, not its original lexical form or arbitrary-precision mathematical value. Applications requiring raw-input fidelity would need a separate policy and validation layer.

`INTEGER` represents bounded signed 64-bit integers; `REAL` uses approximate binary floating-point values. `STRICT` does not by itself impose positivity, nonnegativity or finiteness of real values.

### 2.3. Sign and finite-range constraints

| Attribute | Required condition for a non-null value |
|---|---|
| `Vehicle.engineSize` | REAL, finite and greater than zero |
| `Vehicle.capacity` | INTEGER, greater than zero |
| `Vehicle.currentMileage` | INTEGER, at least zero |
| `Vehicle.dailyHireRate` | REAL, finite and greater than zero |
| `HireAgreement.mileageBeforeHire` | INTEGER, at least zero |
| `HireAgreement.mileageAfterHire` | INTEGER, at least `mileageBeforeHire` |
| `Staff.salary` | REAL, finite and at least zero |

The implemented finite check for a real attribute is separate from its sign constraint, e.g.:

```sql
CONSTRAINT chk_vehicle_dailyhirerate_positive
CHECK (dailyHireRate > 0)
CONSTRAINT chk_vehicle_dailyhirerate_finite
CHECK (dailyHireRate BETWEEN -1.7976931348623157e308
                         AND 1.7976931348623157e308)
```

The range bounds are the finite double-precision extremes. Infinite values fail the range check. SQLite can convert NaN into SQL NULL, so a nullable REAL may retain NULL rather than a nonfinite stored value; the mandatory daily rate rejects NULL. The nonnegative initial mileage and interattribute mileage ordering jointly enforce nonnegativity of any supplied return mileage, avoiding a redundant check. Exact monetary calculations are outside scope (UIDD §14).

## 3. Canonical date validation

Dates use `TEXT` rather than a nonexistent STRICT `DATE` type. The representation is defined in UIDD §11: valid `YYYY-MM-DD`, years 0001–9999. The fixed-width format allows chronological ordering by text comparison. A shape check alone would accept dates such as February 30, while a date-function check alone would not ensure the canonical input shape and could evaluate nondeterministic date expressions.

The implementation uses staged validation, illustrated by the actual client DOB constraint:

```sql
CONSTRAINT chk_client_dateofbirth_calendar
CHECK (CASE
    WHEN dateOfBirth IS NULL THEN 1
    WHEN instr(dateOfBirth, char(0)) <> 0 THEN 0
    WHEN dateOfBirth NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN 0
    WHEN substr(dateOfBirth, 1, 4) = '0000' THEN 0
    ELSE date(dateOfBirth, '+0 days') IS NOT NULL
         AND date(dateOfBirth, '+0 days') = dateOfBirth
END)
```

The same pattern applies to `Client.dateOfBirth`, `Staff.dateOfBirth`, `Staff.dateJoined`, `HireAgreement.hireStartDate` and `HireAgreement.hireEndDate`.

The CASE branches have separate responsibilities:

1. Permit NULL at the domain-check level; independent `NOT NULL` constraints determine mandatory dates.
2. Reject embedded NUL, which may otherwise affect string functions and pattern matching.
3. Enforce the precise digit-and-separator pattern before calendar evaluation.
4. Exclude year zero under the adopted year range.
5. Normalize the date using `date(value, '+0 days')` and require a non-null result equal to the original text. This checks actual calendar validity, including leap years and out-of-range month/day combinations.

SQLite uses lazy CASE evaluation. Inputs such as `now` are rejected by the shape check rather than evaluated as nondeterministic date functions inside a CHECK. Adding `'+0 days'` ensures date normalization is performed rather than merely reproducing the supplied string. The explicit `IS NOT NULL` is essential: a CHECK result of NULL does not reject a row. The static date constraint does not compare DOB with the current date; that dynamic rule belongs to triggers (TDSM §4).

## 4. Identifier domains and comparison

All ten identifier columns use `TEXT COLLATE NOCASE NOT NULL`, supplemented by a primary key, alternate key or foreign key declaration as applicable. ASCII case-insensitive comparison simplifies searches and selection for modifications without accepting lowercase stored identifiers. `NOCASE` folds ASCII letters, not arbitrary Unicode; this is sufficient because the adopted identifier alphabet is ASCII.

For example, `Outlet.outletNumber` uses the following actual checks:

```sql
CONSTRAINT chk_outlet_outletnumber_nonempty
CHECK (length(outletNumber) > 0)
CONSTRAINT chk_outlet_outletnumber_no_nul
CHECK (instr(outletNumber, char(0)) = 0)
CONSTRAINT chk_outlet_outletnumber_printable_ascii
CHECK (outletNumber NOT GLOB '*[^!-~]*')
CONSTRAINT chk_outlet_outletnumber_uppercase
CHECK (outletNumber = UPPER(outletNumber) COLLATE BINARY)
CONSTRAINT chk_outlet_outletnumber_underscores
CHECK (outletNumber NOT GLOB '_*'
   AND outletNumber NOT GLOB '*_'
   AND outletNumber NOT GLOB '*__*')
```

The nonempty check is necessary because an empty string contains no character outside the allowed range. The explicit NUL check is separate because SQLite string and pattern functions can treat embedded NUL specially. The GLOB range covers printable ASCII characters `!` through `~`. The uppercase comparison must explicitly use `COLLATE BINARY`: under `NOCASE`, a lowercase input would compare equal to its uppercase counterpart and defeat the canonical storage rule. The last check enforces the separator convention without prohibiting valid internal underscores.

For instance, storing `O001` and retrieving it using `o001` is valid, but storing `o001` is rejected. `REG001` and `REG_001` remain distinct. No automatic normalization is performed. The same checks are applied to all primary, alternate and foreign identifier columns so cascading updates and new associations use the same domain. The application binds lookup values as parameters to accommodate punctuation safely.

## 5. E.164-style phone and fax syntax

The four phone and fax attributes use nullable `TEXT`. The actual check pattern for a phone attribute is:

```sql
CHECK (instr(phoneNumber, char(0)) = 0)
CHECK (length(phoneNumber) BETWEEN 2 AND 16
   AND phoneNumber GLOB '+[1-9]*'
   AND substr(phoneNumber, 2) NOT GLOB '*[^0-9]*')
```

The length includes the leading plus; the first digit must be 1–9. In SQLite GLOB, `*` is a wildcard for a sequence of characters, not repetition of the preceding character class. The substring check therefore independently ensures that all remaining characters are ASCII digits. The NUL check excludes embedded null characters. These rules apply to `Outlet.phoneNumber`, `Outlet.faxNumber`, `Client.phoneNumber` and `Staff.homePhoneNumber`, with separately named constraints. They preserve the representation of UIDD §2 without claiming actual number validity. NULL is permitted by the CHECK semantics explained in §7.

## 6. Other textual domains

Ordinary names, addresses, make, model and job title use `TEXT`. Each such column receives a named nonblank and NUL check, for example:

```sql
CONSTRAINT chk_client_firstname_nonblank
CHECK (length(trim(firstName, char(9,10,11,12,13,32))) > 0)
CONSTRAINT chk_client_firstname_no_nul
CHECK (instr(firstName, char(0)) = 0)
```

`trim()` is used only for validation. It removes the listed ASCII whitespace characters at the ends of the expression, not from the stored attribute, and does not enforce Unicode whitespace classification. Optional text passes when NULL. A `NOT NULL` constraint is separate for mandatory text. The more restrictive identifier, date and phone domains already exclude blank values; the sex domain also excludes such values and NUL through binary exact membership:

```sql
sex TEXT NOT NULL
    CONSTRAINT chk_staff_sex_code
    CHECK (sex IN ('M', 'F', 'O'))
```

Adding equivalent general checks to those columns would be redundant. Ordinary descriptive text retains Unicode support and its permitted whitespace.

## 7. CHECK semantics and nullability

A SQLite CHECK fails when its expression evaluates to numeric zero. A nonzero or NULL result passes. Thus `CHECK (salary >= 0)` accepts NULL if `salary` is optional, and the same expression rejects a negative stored salary. Writing `salary IS NULL OR salary >= 0` is unnecessary for this case. This policy separates attribute presence from validity when present.

The special case is date validation: a malformed value can cause a date function to return NULL even though the input itself is non-null. The date check explicitly rejects a NULL normalization result. The initial `WHEN ... IS NULL` clause is for genuine SQL NULL input. A mandatory date also has `NOT NULL`.

The constraints apply to resulting stored values on inserts and updates; they do not transform input. No use is made of `PRAGMA ignore_check_constraints` to bypass them.

## 8. Column and table constraints

Single-attribute domain checks are attached to their corresponding column. The two cross-attribute agreement rules are table constraints:

```sql
CONSTRAINT chk_hireagreement_date_order
    CHECK (hireEndDate >= hireStartDate),
CONSTRAINT chk_hireagreement_mileage_order
    CHECK (mileageAfterHire >= mileageBeforeHire)
```

The date check permits same-day rentals. The mileage check permits a NULL return value. Since initial mileage is mandatory and nonnegative, any supplied return mileage is also nonnegative.

SQLite permits references to other columns even within a column CHECK, so the distinction is an organizational convention rather than a claim that cross-column checks are impossible there. Foreign keys are also declared at table level, e.g.:

```sql
FOREIGN KEY (clientNumber) REFERENCES Client(clientNumber)
    ON DELETE RESTRICT ON UPDATE CASCADE
```

CHECK constraints cannot use subqueries. Comparing against another agreement or nondeterministic current-date validation therefore uses the triggers documented in TDSM.

## 9. Constraint naming and diagnostic policy

All CHECK constraints have explicit descriptive names following `chk_<relation>_<responsibility>`, with the attribute included where applicable (e.g. `chk_vehicle_capacity_positive`, `chk_hireagreement_mileage_order`). Naming clarifies responsibility in source and supports diagnostic assertions in tests. Primary, alternate and foreign key constraints use ordinary SQLite declarations; explicit names are not needed for the selected diagnostics.

A tuple may violate multiple constraints simultaneously. SQLite's choice and ordering of reported failures is not an application interface guarantee. Negative tests isolate the intended violation and verify the relevant diagnostic where appropriate, rather than interpreting any `IntegrityError` as sufficient evidence of a particular CHECK. No custom error hierarchy is introduced.

## 10. Foreign key enforcement

SQLite foreign key enforcement is connection-specific. Declaring a foreign key in the schema is insufficient if the connection has enforcement disabled. Every connection opened by the implementation is configured and verified before use:

```python
conn.execute('PRAGMA foreign_keys = ON;')
if conn.execute('PRAGMA foreign_keys;').fetchone() != (1,):
    raise RuntimeError('Foreign key enforcement is disabled or unavailable.')
```

This configuration must occur before an active transaction; changing the setting within a transaction is ineffective. The shared connection initializer handles cleanup on failure (DML §1). A connection with enforcement disabled can accept otherwise invalid references, so tests and the application use the configured helper. The system does not attempt to defend against external clients intentionally disabling integrity mechanisms or editing the database file.

## 11. Indexing scope

The five TEXT primary keys and the unique client driving license number establish six implicit SQLite indexes. Their purpose is to enforce uniqueness, with index-based retrieval also available to the query planner. No explicit indexes are defined for foreign keys, rental dates or other attributes. Part 2 and the assignment prompt establish neither a workload size nor a performance objective that justifies an additional indexing strategy. This is a scope decision for a small demonstration, not a claim that these indexes would suffice for a production workload. In particular, overlap checks and retrieval by unindexed foreign keys may scan rows; production indexing would require measurement and workload analysis.

The full inspection displays index metadata; the local demonstration reported six implicit indexes. Tests check that no additional explicit indexes are introduced.

## Conclusion

The declarative mechanisms enforce the intended stored domains and relational structure with `STRICT`, key constraints, referential actions and named CHECK constraints. Dynamic and cross-tuple requirements use TDSM's triggers. Operational configuration and transaction guarantees are described in DML. The complete executable definitions are in `sql/schema.sql`; the table in [traceability.md](traceability.md) maps the individual requirements to their tests.

## Technical references

- SQLite, [CREATE TABLE](https://www.sqlite.org/lang_createtable.html).
- SQLite, [STRICT Tables](https://www.sqlite.org/stricttables.html).
- SQLite, [Datatypes](https://www.sqlite.org/datatype3.html).
- SQLite, [SQL expressions and CASE](https://www.sqlite.org/lang_expr.html).
- SQLite, [Date and time functions](https://www.sqlite.org/lang_datefunc.html).
- SQLite, [Foreign key support](https://www.sqlite.org/foreignkeys.html).
