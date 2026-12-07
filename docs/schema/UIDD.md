# Unspecified Issues and Design Decisions (UIDD)

## Introduction

Part 2 establishes the logical model, five retrieval transactions and integrity constraints for Reliable Rentals. Part 3 implements that model using Python and SQLite. Several details required for a concrete implementation are not completely determined by Part 2. This document distinguishes clarifications, additional restrictions, operational policies and implementation conventions from the original requirements. It does not claim that every design choice below was explicitly required by Part 2.

The five relations, their attributes and their four foreign key relationships are retained. The implementation does not introduce additional relations or extend the logical model to solve operational issues beyond the scope of this demonstration. The technical enforcement mechanisms are described in [SDSM](SDSM.md), [TDSM](TDSM.md) and [DML](DML.md).

## 1. Staff sex codes and nullability

Part 2 requires sex to use an agreed set of valid codes or values, without defining the set. The implementation adopts the uppercase codes `M`, `F` and `O` (male, female and other). No automatic conversion of input is performed. The attribute is mandatory.

The code set resolves an unspecified domain. Making the attribute mandatory is an additional design restriction: Part 2's required-data examples do not explicitly list it. This decision is not a claim that the original specification requires it.

For other attributes, the mandatory-data lists in Part 2 §4.4 are used as the baseline; the designated primary, foreign and alternate keys are mandatory. Attributes not identified as mandatory are treated as optional. In particular, client and staff dates of birth remain nullable. The example lists in Part 2 are not necessarily exhaustive, so the resulting nullability policy is an explicit implementation interpretation.

## 2. Phone and fax number representation

Part 2 requires telephone numbers to be stored as text in a consistent format. The implementation adopts an E.164-style syntactic representation: a leading `+` followed by one to fifteen ASCII digits, the first digit being nonzero. This applies to `Outlet.phoneNumber`, `Outlet.faxNumber`, `Client.phoneNumber` and `Staff.homePhoneNumber`. Each is optional.

Spaces, hyphens, parentheses, extensions and leading zero country-code prefixes are not permitted in stored values. For example, `+13055550101` is accepted; `305-555-0101` is not. The syntax also accepts short strings such as `+1`; it does not validate actual country codes, national numbering plans, subscriber length, allocation or reachability. This is a consistent representation convention, not full E.164 validation or proof of a working telephone number.

## 3. Inclusive rental intervals

Part 2 prohibits two overlapping hire agreements for the same vehicle, but does not formally specify whether a shared boundary date is an overlap.

Each agreement occupies the closed calendar interval `[hireStartDate, hireEndDate]`. Both endpoints are included. Agreements A and B for the same vehicle conflict if A starts on or before B ends and A ends on or after B starts. An agreement ending on November 15 and another beginning on November 15 therefore overlap. An agreement beginning November 16 does not conflict with the first agreement solely on those dates.

This avoids assuming that time-of-day availability exists in a model storing dates only. The rule applies to all agreements, independently of mileage and whether the intended period is past or future.

## 4. Same-day hire agreements

An agreement may have identical start and end dates. This is consistent with Part 2's prohibition of an end date *earlier* than the start date rather than a prohibition of equality. The agreed interval occupies one calendar day and must satisfy all other constraints, including nonoverlap for its vehicle.

No minimum elapsed rental duration or time-of-day data is introduced.

## 5. Current date convention

Part 2 requires dates of birth to precede the current date. The implementation adopts the UTC calendar date as returned by SQLite's `date('now')`. A DOB equal to the current UTC date or later is rejected; a valid earlier date is permitted. A missing DOB remains permitted. UTC avoids dependence on the host's local timezone convention; it is also used by the rental history queries in §12.

No minimum age, maximum age or relationship between DOB and employment date is prescribed by Part 2. Such rules are not introduced. Correct system time is assumed; clock synchronization and rollback management are outside scope.

## 6. Key modification and referential actions

Part 2 explicitly restricts deletion of referenced clients, vehicles and outlets. The implementation uses `ON DELETE RESTRICT` for all four foreign keys. A dependent agreement, vehicle or staff member must be removed or validly reassigned as appropriate before its referenced parent may be deleted.

Part 2 does not specify the treatment of primary key modifications. The implementation permits modifications to identifiers, subject to their domains and uniqueness, and propagates changes to referenced keys through `ON UPDATE CASCADE`. Cascading updates preserve associations instead of requiring users to update dependent tuples manually. This is an additional referential action policy, not a requirement for immutable identifiers. No identifier generation or key-history mechanism is introduced.

## 7. Identifier representation and comparison

The five primary keys, four foreign key columns and client alternate key are represented as `TEXT`. Part 2 does not prescribe their lexical syntax. A consistent identifier policy is adopted:

- A stored identifier is nonempty, contains no embedded NUL and uses printable non-whitespace ASCII characters (code points 33–126).
- ASCII letters must be uppercase in stored identifiers. Case-insensitive comparison uses SQLite's `NOCASE` collation. Input is rejected rather than silently converted to uppercase when stored.
- A single internal underscore is allowed as a separator in place of whitespace. Leading, trailing and consecutive underscores are prohibited. Other printable non-whitespace punctuation is permitted.
- No application-specific maximum identifier length or numeric-only identifier format is imposed.

Thus `REG001` and `REG_001` are distinct valid identifiers. `reg001` cannot be stored, but can be used to retrieve `REG001` in a case-insensitive lookup. `_REG`, `REG_` and `REG__001` are invalid. Punctuation is handled as data through parameterized SQL rather than interpolated into statements.

These restrictions intentionally narrow the possible identifier domain and are additional decisions, not assertions about the syntax of real registration or driving license numbers. ASCII-only identifiers do not restrict ordinary descriptive text to ASCII. No real-world equivalence rule is inferred beyond the adopted collation and storage convention.

## 8. General textual domains

Non-null textual attributes must contain at least one character other than the six ASCII whitespace characters (horizontal tab, line feed, vertical tab, form feed, carriage return and space; codes 9–13 and 32). Embedded NUL is prohibited. This prevents empty and entirely ASCII-whitespace values from satisfying a textual domain merely because they are not NULL.

Ordinary descriptions, names and addresses retain Unicode support. Leading, trailing and internal whitespace are preserved wherever the more specific domain permits them; the implementation validates rather than trims stored values. Full Unicode whitespace classification, name validation and address normalization are not imposed. Optional text may be SQL NULL; an empty string is not used as its substitute.

Stronger rules for identifiers, telephone numbers, dates and sex codes also satisfy the general nonblank/NUL policy, so redundant constraints need not be added to them.

## 9. Mileage representation

All mileage attributes use nonnegative whole numbers: `Vehicle.currentMileage`, `HireAgreement.mileageBeforeHire` and `HireAgreement.mileageAfterHire` when present. This resolves the unspecified numerical granularity of mileage. Return mileage may be NULL. If provided, it must be at least the initial mileage; since initial mileage is mandatory and nonnegative, this also implies nonnegativity of return mileage.

No cross-agreement odometer continuity, automatic updating of the vehicle's current mileage, or additional bound relating current mileage to previous agreements is imposed. Part 2 does not specify those policies or the workflow needed to maintain them.

## 10. Historical preservation policy

Part 2 §2 states:

> Previous hire agreements are kept in the database to maintain a history of vehicle rentals.

Part 2 §4.2 states:

> We would also prevent deleting a client or vehicle referenced by an existing hire agreement, since the company needs to maintain its rental history. Similarly, an outlet cannot be deleted while staff or vehicles still reference it unless those records are reassigned first.

These statements establish the importance of retaining history and explicitly identify deletion restrictions for referenced entities. They do not fully specify an immutable historical record, an agreement lifecycle, cancellation and correction mechanisms, or historical snapshots of associated attributes. Part 2 expressly uses the client's current information rather than historical copies.

The implementation therefore adopts a permissive historical preservation policy. A hire agreement may be physically deleted regardless of its intended dates or recorded return mileage. Its client, vehicle, dates, identifier and other attributes may be modified subject to all existing integrity constraints. Referenced entity attributes may change, and a client or vehicle may be deleted once no hire agreements reference it. These operations can alter or remove the historical information available in the database. No guarantee against such changes is asserted.

A stronger preservation policy could prohibit physical deletion, restrict attribute or association changes, maintain versions and historical snapshots, introduce cancellation or annulment records, or require tombstones and auditable replacements. Such mechanisms would require additional business decisions or an extended model. None is justified solely by the supplied specification. Restricting parent deletion protects extant references; it does not guarantee that agreements themselves are retained.

The database supports the maintenance and retrieval of rental history but does not guarantee preservation against authorized modifications or deletions. This is an intentional limitation and must not be confused with an immutable audit trail. Destructive reset of the demonstration database is a separate operational decision documented in DEMO.

## 11. Canonical calendar dates

All date attributes use valid calendar dates in canonical ISO 8601 extended calendar-date form, `YYYY-MM-DD`, with years `0001` through `9999`. Existing nullability is unchanged: both hire dates are mandatory; client and staff DOB and staff date joined are optional. Values include exactly four year digits, two month digits and two day digits separated by hyphens; the calendar date must exist, including the applicable leap-year rules.

The representation is unambiguous and orders chronologically under ordinary string comparison. This permits the date ordering and interval constraints to use text comparisons after validation. Dates are stored without times or timezone offsets. No further date range, age or scheduling restrictions are introduced except the DOB and rental rules already described.

## 12. Rental History Query Semantics

Part 2 specifies the following retrieval questions:

- What vehicles has a particular client rented before?
- Which clients have rented a specific vehicle?

The questions concern prior rental events rather than every contractual association between clients and vehicles. The logical model, however, stores intended rental dates and optional return mileage, not actual commencement or return dates or an explicit rental lifecycle status.

The implementation therefore adopts the intended commencement date as an approximation of historical rental activity. Queries 2 and 4 retrieve one tuple per associated hire agreement whose `hireStartDate` is strictly earlier than the current UTC calendar date:

```sql
AND h.hireStartDate < date('now')
```

Agreements whose intended commencement is today or later are excluded, regardless of recorded return mileage. Agreements with earlier intended commencement dates are included regardless of intended termination date or whether return mileage has been recorded. Multiple qualifying agreements between the same client and vehicle remain separate results.

The returned results include the hire identifier, client or vehicle details, intended rental dates and mileage attributes. Results are not a guarantee that an agreement actually commenced, was fulfilled or was completed. In particular, an unfulfilled past agreement may qualify, and a rental that actually began earlier today is excluded because the model has date-level rather than time-level resolution. This limitation is explicitly presented by the demonstration.

This policy prioritizes fidelity to the historical wording of Part 2 over unrestricted association retrieval, without extending the logical model or inventing a completion indicator. The UTC convention is consistent with Section 5. Results are time-dependent: an existing agreement may become eligible as the UTC calendar date advances.


## 13. Finite numerical values

All stored non-null numerical values must be finite. SQLite `INTEGER` already has a bounded signed 64-bit representation. For `REAL` columns, a finite-range check excludes positive and negative infinity, in addition to each column's sign requirement. SQLite may convert a NaN supplied by a caller into SQL NULL; nullable attributes can therefore accept the resulting NULL, while mandatory attributes reject it. This policy concerns stored values and does not guarantee preservation or validation of every raw input representation. See SDSM §2.

## 14. Monetary representation

`dailyHireRate` and `salary` use `REAL`, subject to their respective positive and nonnegative constraints and finite-value policy. SQLite's binary floating-point representation is approximate; it is not an exact decimal monetary type. Part 2 does not specify currencies, minor units, rounding or financial calculation requirements. No additional currency column, rounding constraint or exact monetary arithmetic mechanism is introduced. This is appropriate for the demonstration's storage and retrieval scope, not a claim of suitability for accounting.

## 15. Classification of decisions

| Section | Primary classification | Relationship to Part 2 |
|---|---|---|
| 1 | Domain clarification and additional restriction | Sex code set unspecified; mandatory sex is additional; other nullability follows the adopted reading of required-data examples |
| 2 | Representation convention | Consistent text format required; particular syntax chosen |
| 3 | Business rule clarification | Overlap required; boundary semantics unspecified |
| 4 | Business rule clarification | Equality permitted by the stated date-order constraint |
| 5 | Implementation convention | Earlier-than-current-date requirement explicit; UTC chosen |
| 6 | Referential policy | Deletion restrictions explicit; update cascades additional |
| 7 | Additional domain restrictions and convention | Identifier syntax and collation not prescribed |
| 8 | Additional domain restrictions | Nonblank and NUL rules not explicitly specified |
| 9 | Domain clarification | Nonnegative mileage and ordering required; whole-number granularity chosen |
| 10 | Preservation policy and limitation | Retention goal and reference protection explicit; immutability not guaranteed |
| 11 | Representation and domain clarification | Valid calendar dates required; canonical format and year range selected |
| 12 | Query interpretation and limitation | Historical wording respected using intended start date, not actual lifecycle status |
| 13 | Domain clarification | Finite stored numerical values adopted |
| 14 | Implementation convention and limitation | No exact monetary arithmetic or currency semantics prescribed |

## Conclusion

The design resolves the implementation ambiguities without presenting the chosen restrictions and conventions as if they all originated in Part 2. The resulting constraints and limitations are reflected in the schema, trigger definitions and retrieval operations, and traced to their verification evidence in [the RTM](traceability.md).
