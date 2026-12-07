# Requirements Traceability Matrix (RTM)

## 1. Scope and verification status

This is the consolidated matrix for the frozen Reliable Rentals implementation. All 97 original STR, DOM, BUS and MGT identifiers are retained. P2 refers to the Part 2 submission (`REPORTS/part2.pdf`, supplied during design as `final.pdf`); P3 refers to the assignment instructions. UIDD, SDSM, TDSM, DML and DEMO refer to the approved design documents. Implementation references below use filenames under `sql/` or `src/`. Test references are fully qualified Python unittest identifiers; all listed methods were discovered and executed against the supplied SQL and Python packages.

**Reference verification environment:** Python 3.13.5, SQLite 3.46.1. The final `src/`, `sql/` and `tests/` packages were freshly extracted and the complete suite rerun during documentation consolidation: 88/88 tests passed. Original suite: 68/68 passed. First audited suite: 79/79 passed. Corrective suite: 86/86 passed. Rental-history revision: 88/88 passed. All 97 requirements have explicit implementation and executed-test references. This is requirements-level traceability and representative behavioral evidence, not a proof over every possible input or environment, nor a code/branch-coverage measurement.

The frozen baseline incorporates the history-filter change to Queries 2 and 4, improved compact inspection and screenshot evidence, and strengthened tests. The SQL definitions, sample records and Queries 1, 3 and 5 were unchanged by the final corrective actions.

**Local verification:** the operator reports successful unit test execution on Python 3.9.6 with SQLite 3.51.0 on macOS 26.5.2 (build 25F84). The supplied local terminal output independently shows a successful full demonstration: five tables, six triggers, six implicit indexes, all 26 tuples and five expected query results. All 13 local demonstration screenshots were reviewed and incorporated into the final report, together with nine supplemental images reproducing the verbatim SQL source. Additional platform versions remain unverified. The implementation is frozen subject to concrete defects or requirement violations. Verification applies to the identified packages and reported local execution, not arbitrary future modifications.

## 2. Audit findings and changes

| Finding | Action |
|---|---|
| Generic IntegrityError assertions could allow an unrelated constraint to mask a defect. | Assert the named CHECK, trigger diagnostic, NOT NULL, type or FK failure as appropriate. |
| Positive identifier and collation tests focused on Outlet. | Exercise all ten identifier columns, including valid cascade-propagated FK identifiers. |
| PK uniqueness was tested on insertion only. | Test duplicate primary-key updates in each relation. |
| Outlet deletion tested two child relationships simultaneously. | Isolate each of the four relationships. |
| REPLACE deletion restrictions were tested only on Outlet. | Test all referenced parents and Client alternate-key replacement. |
| Optional NULL acceptance mainly tested updates. | Test insertion of all nullable columns as NULL. |
| Foreign-key configuration failure was not explicitly simulated. | Mock failed PRAGMA verification and assert connection closure. |
| Resource ownership and missing-file checks did not exercise every operational module. | Add success/failure closure tests and missing-path tests across modules. |
| Overlap rollback test could fail on the first modified row. | Add a multi-row insert whose first row is valid and second overlaps. |
| Demonstration prompts were not in the original automated suite. | Add two demo tests for the 13 screenshot prompts, independent stages and deterministic reset. |

### Corrective review

| Finding | Correction / evidence |
|---|---|
| Existing-identifier query coverage was incomplete. | Independently specified full expected rows for each of the five existing input identifiers per query, also exercised in lowercase. All five deliberately restricted query mutations are detected by the new tests. |
| Actual operational connection modes were not verified. | Assert each operation requests its assigned mode while executing against a real temporary database. Both deliberately introduced read-only-to-read-write regressions are detected. |
| Compact schema evidence omitted data types, keys and nullability; empty relations showed only counts. | Compact output now derives type, nullability, PK, AK and FK metadata from SQLite; shows FK referential actions and trigger names; the empty relations section executes all five contents queries and presents their headers and zero-row results. Screenshot sequence remains 13 prompts. |

Rental-history semantics have been revised by explicit approval: Queries 2 and 4 retrieve one row per matching agreement whose intended start date is strictly earlier than the current UTC date. Same-day and future starts are excluded, regardless of mileage; past starts remain eligible regardless of intended end date or return mileage. Actual commencement and completion are not verified. Local unit tests and the complete uninterrupted demonstration have succeeded. All 13 original demonstration screenshots have been captured and reviewed for legibility. Nine additional source renderings supplement the compact schema view; the demonstration still has 13 screenshot prompts.

## 3. Requirement-level implementation and test mapping

Status `Pass` means the cited methods passed for the scenarios they exercise. Some rows share test methods, and grouped tests use subtests. Negative tests check targeted diagnostics where appropriate. The identifiers describe the original requirements, not additional constraints.

### Structural and relational requirements

| ID | Requirement | Source | Actual implementation | Executed test methods | Status |
|---|---|---|---|---|---|
| STR-01 | All five relations exist with specified attributes | P2 §1 | schema.sql: five CREATE TABLE definitions | `tests.schema.test_structure.StructureTests.test_tables_and_columns` | Pass |
| STR-02 | Each relation has its designated primary key | P2 §1, §4.1 | schema.sql: PRIMARY KEY | `tests.schema.test_structure.StructureTests.test_tables_and_columns` | Pass |
| STR-03 | Primary keys are unique | P2 §4.1 | schema.sql: PRIMARY KEY | `tests.schema.test_primary_keys.PrimaryKeyTests.test_duplicate_primary_keys`<br>`tests.schema.test_primary_keys.PrimaryKeyTests.test_duplicate_primary_key_updates` | Pass |
| STR-04 | Primary keys cannot be NULL | P2 §4.1 | schema.sql: NOT NULL and PRIMARY KEY | `tests.schema.test_primary_keys.PrimaryKeyTests.test_null_primary_keys` | Pass |
| STR-05 | Driving license numbers are unique and mandatory | P2 §4.3–4.4 | schema.sql: Client.drivingLicenseNumber UNIQUE NOT NULL | `tests.schema.test_alternate_keys.AlternateKeyTests.test_duplicate_license`<br>`tests.schema.test_alternate_keys.AlternateKeyTests.test_null_license` | Pass |
| STR-06 | Mandatory non-key attributes reject NULL | P2 §4.4, UIDD §1 | schema.sql: NOT NULL | `tests.schema.test_structure.StructureTests.test_tables_and_columns`<br>`tests.schema.test_nullability.NullabilityTests.test_mandatory_attributes` | Pass |
| STR-07 | Optional attributes accept NULL | P2 §4.4, UIDD | schema.sql: nullable attributes | `tests.schema.test_structure.StructureTests.test_tables_and_columns`<br>`tests.schema.test_nullability.NullabilityTests.test_optional_attributes`<br>`tests.schema.test_nullability.NullabilityTests.test_optional_attributes_on_insert` | Pass |
| STR-08 | All four foreign keys reference existing tuples | P2 §4.2 | schema.sql: four FOREIGN KEY clauses | `tests.schema.test_foreign_keys.ForeignKeyTests.test_fk_definitions`<br>`tests.schema.test_foreign_keys.ForeignKeyTests.test_missing_parent` | Pass |
| STR-09 | Referenced entities cannot be deleted | P2 §4.2 | schema.sql: ON DELETE RESTRICT | `tests.schema.test_foreign_keys.ForeignKeyTests.test_each_relationship_independently_restricts_deletion` | Pass |
| STR-10 | Referenced key updates cascade | UIDD §6 | schema.sql: ON UPDATE CASCADE | `tests.schema.test_foreign_keys.ForeignKeyTests.test_cascade_key_update` | Pass |
| STR-11 | All relations enforce declared storage types | SDSM §2 | schema.sql: STRICT and declared types | `tests.schema.test_structure.StructureTests.test_strict_tables`<br>`tests.schema.test_structure.StructureTests.test_tables_and_columns`<br>`tests.schema.test_data_types.DataTypeTests.test_storage_classes`<br>`tests.schema.test_data_types.DataTypeTests.test_lossless_numeric_coercion` | Pass |
| STR-12 | All six triggers exist on intended relations | TDSM §1 | triggers.sql: six CREATE TRIGGER statements | `tests.schema.test_structure.StructureTests.test_triggers` | Pass |

### Attribute domain requirements

| ID | Requirement | Source | Actual implementation | Executed test methods | Status |
|---|---|---|---|---|---|
| DOM-01 | Daily hire rate is positive | P2 §4.5 | schema.sql: chk_vehicle_dailyhirerate_positive | `tests.schema.test_numeric_domains.NumericDomainTests.test_positive_values` | Pass |
| DOM-02 | Current mileage is nonnegative | P2 §4.5 | schema.sql: chk_vehicle_currentmileage_nonnegative | `tests.schema.test_numeric_domains.NumericDomainTests.test_nonnegative_values` | Pass |
| DOM-03 | Vehicle capacity is a positive whole number | P2 §4.5 | schema.sql: capacity INTEGER, STRICT, chk_vehicle_capacity_positive | `tests.schema.test_numeric_domains.NumericDomainTests.test_positive_values`<br>`tests.schema.test_data_types.DataTypeTests.test_storage_classes` | Pass |
| DOM-04 | Engine size is positive | P2 §4.5 | schema.sql: chk_vehicle_enginesize_positive | `tests.schema.test_numeric_domains.NumericDomainTests.test_positive_values` | Pass |
| DOM-05 | Mileage before hire is nonnegative | P2 §4.5 | schema.sql: chk_hireagreement_mileagebeforehire_nonnegative | `tests.schema.test_numeric_domains.NumericDomainTests.test_nonnegative_values` | Pass |
| DOM-06 | Non-null mileage after hire is nonnegative | UIDD §9 | schema.sql: before >= 0 and chk_hireagreement_mileage_order | `tests.schema.test_numeric_domains.NumericDomainTests.test_nonnegative_values` | Pass |
| DOM-07 | Salary is nonnegative | P2 §4.5 | schema.sql: chk_staff_salary_nonnegative | `tests.schema.test_numeric_domains.NumericDomainTests.test_nonnegative_values` | Pass |
| DOM-08 | Non-null mileage values are whole numbers | UIDD §9 | schema.sql: three mileage columns INTEGER in STRICT tables | `tests.schema.test_data_types.DataTypeTests.test_storage_classes` | Pass |
| DOM-09 | All stored non-null REAL values are finite | UIDD §13 | schema.sql: *_finite checks and sign checks | `tests.schema.test_numeric_domains.NumericDomainTests.test_finite_real_values`<br>`tests.schema.test_numeric_domains.NumericDomainTests.test_nan_storage_semantics` | Pass |
| DOM-10 | Identifiers cannot be empty | UIDD §7 | schema.sql: *_nonempty | `tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections` | Pass |
| DOM-11 | Identifiers contain only printable non-whitespace ASCII | UIDD §7 | schema.sql: *_printable_ascii and *_no_nul | `tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections` | Pass |
| DOM-12 | Identifiers are stored in uppercase form | UIDD §7 | schema.sql: *_uppercase (UPPER and COLLATE BINARY) | `tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections` | Pass |
| DOM-13 | Identifier comparisons are ASCII case-insensitive | UIDD §7 | schema.sql: COLLATE NOCASE on all ten identifier columns | `tests.schema.test_text_domains.TextDomainTests.test_all_identifier_columns_accept_and_compare_valid_values`<br>`tests.schema.test_text_domains.TextDomainTests.test_identifier_format_and_comparison`<br>`tests.queries.test_queries.QueryTests.test_parameters_and_case_insensitive_lookup` | Pass |
| DOM-14 | Leading underscores prohibited | UIDD §7 | schema.sql: *_underscores | `tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections` | Pass |
| DOM-15 | Trailing underscores prohibited | UIDD §7 | schema.sql: *_underscores | `tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections` | Pass |
| DOM-16 | Consecutive underscores prohibited | UIDD §7 | schema.sql: *_underscores | `tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections` | Pass |
| DOM-17 | Valid single internal underscores permitted | UIDD §7 | schema.sql: *_underscores permits internal single underscore | `tests.schema.test_text_domains.TextDomainTests.test_all_identifier_columns_accept_and_compare_valid_values` | Pass |
| DOM-18 | Distinct valid identifier spellings remain distinct unless collation-equivalent | UIDD §7 | schema.sql: COLLATE NOCASE; no removal of punctuation or underscores | `tests.schema.test_text_domains.TextDomainTests.test_all_identifier_columns_accept_and_compare_valid_values`<br>`tests.schema.test_text_domains.TextDomainTests.test_identifier_format_and_comparison` | Pass |
| DOM-19 | Non-null text cannot be empty | UIDD §8 | schema.sql: nonblank/nonempty or stronger specialized domain | `tests.schema.test_text_domains.TextDomainTests.test_descriptive_text`<br>`tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections`<br>`tests.schema.test_text_domains.TextDomainTests.test_phone_and_fax_syntax`<br>`tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates`<br>`tests.schema.test_text_domains.TextDomainTests.test_sex_codes` | Pass |
| DOM-20 | Non-null text cannot consist only of six ASCII whitespace characters | UIDD §8 | schema.sql: *_nonblank and specialized formats | `tests.schema.test_text_domains.TextDomainTests.test_descriptive_text`<br>`tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections`<br>`tests.schema.test_text_domains.TextDomainTests.test_phone_and_fax_syntax`<br>`tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates`<br>`tests.schema.test_text_domains.TextDomainTests.test_sex_codes` | Pass |
| DOM-21 | Embedded NUL prohibited in text | UIDD §8 | schema.sql: *_no_nul, *_calendar, chk_staff_sex_code | `tests.schema.test_text_domains.TextDomainTests.test_descriptive_text`<br>`tests.schema.test_text_domains.TextDomainTests.test_identifier_rejections`<br>`tests.schema.test_text_domains.TextDomainTests.test_phone_and_fax_syntax`<br>`tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates`<br>`tests.schema.test_text_domains.TextDomainTests.test_sex_codes` | Pass |
| DOM-22 | Ordinary descriptions retain Unicode support | UIDD §7–8 | schema.sql: TEXT, no ASCII-only descriptive check | `tests.schema.test_text_domains.TextDomainTests.test_descriptive_text` | Pass |
| DOM-23 | Descriptive whitespace preserved where allowed | UIDD §8 | schema.sql: trim used for validation only | `tests.schema.test_text_domains.TextDomainTests.test_descriptive_text` | Pass |
| DOM-24 | Sex codes restricted to M, F, O | P2 §4.5, UIDD §1 | schema.sql: chk_staff_sex_code | `tests.schema.test_text_domains.TextDomainTests.test_sex_codes` | Pass |
| DOM-25 | Phone and fax values follow E.164-style syntax | P2 §4.5, UIDD §2 | schema.sql: *_format and *_no_nul | `tests.schema.test_text_domains.TextDomainTests.test_phone_and_fax_syntax` | Pass |
| DOM-26 | Non-null dates use exact YYYY-MM-DD | UIDD §11 | schema.sql: *_calendar CASE and GLOB | `tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates`<br>`tests.schema.test_date_domains.DateDomainTests.test_valid_leap_and_boundary_dates` | Pass |
| DOM-27 | Calendar dates actually exist | P2 §4.5 | schema.sql: *_calendar date normalization and equality | `tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates`<br>`tests.schema.test_date_domains.DateDomainTests.test_valid_leap_and_boundary_dates` | Pass |
| DOM-28 | Valid leap-year dates permitted | P2 §4.5, UIDD §11 | schema.sql: *_calendar | `tests.schema.test_date_domains.DateDomainTests.test_valid_leap_and_boundary_dates` | Pass |
| DOM-29 | Invalid leap-year dates rejected | P2 §4.5, UIDD §11 | schema.sql: *_calendar | `tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates` | Pass |
| DOM-30 | Calendar years restricted to 0001–9999 | UIDD §11 | schema.sql: *_calendar year/format checks; DOB additionally past | `tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates`<br>`tests.schema.test_date_domains.DateDomainTests.test_valid_leap_and_boundary_dates` | Pass |
| DOM-31 | Nondeterministic date inputs rejected before calendar evaluation | SDSM §3 | schema.sql: lazy CASE, GLOB rejects now before date() | `tests.schema.test_date_domains.DateDomainTests.test_invalid_calendar_dates` | Pass |
| DOM-32 | Optional dates retain nullability | P2 §4.4, SDSM §3 | schema.sql: nullable DOB/dateJoined and *_calendar NULL branch | `tests.schema.test_nullability.NullabilityTests.test_optional_attributes`<br>`tests.schema.test_nullability.NullabilityTests.test_optional_attributes_on_insert` | Pass |

### Business integrity requirements

| ID | Requirement | Source | Actual implementation | Executed test methods | Status |
|---|---|---|---|---|---|
| BUS-01 | Hire end date cannot precede start | P2 §4.6 | schema.sql: chk_hireagreement_date_order | `tests.schema.test_interattribute_constraints.InterattributeTests.test_date_order` | Pass |
| BUS-02 | Return mileage cannot be less than initial mileage | P2 §4.5–4.6 | schema.sql: chk_hireagreement_mileage_order | `tests.schema.test_interattribute_constraints.InterattributeTests.test_mileage_order` | Pass |
| BUS-03 | Missing return mileage permitted | P2 §4.4 | schema.sql: nullable mileageAfterHire and CHECK NULL semantics | `tests.schema.test_interattribute_constraints.InterattributeTests.test_mileage_order`<br>`tests.schema.test_nullability.NullabilityTests.test_optional_attributes_on_insert` | Pass |
| BUS-04 | Same-day rentals permitted absent conflict | UIDD §4 | schema.sql: date_order; triggers.sql: inclusive overlap | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_nonoverlapping_and_same_day` | Pass |
| BUS-05 | Inserted client DOB must precede current UTC date | P2 §4.5, UIDD §5 | triggers.sql: trg_client_dob_insert | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_insert_and_update_today_or_future` | Pass |
| BUS-06 | Modified client DOB must precede current UTC date | P2 §4.5, UIDD §5 | triggers.sql: trg_client_dob_update | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_insert_and_update_today_or_future` | Pass |
| BUS-07 | Inserted staff DOB must precede current UTC date | P2 §4.5, UIDD §5 | triggers.sql: trg_staff_dob_insert | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_insert_and_update_today_or_future` | Pass |
| BUS-08 | Modified staff DOB must precede current UTC date | P2 §4.5, UIDD §5 | triggers.sql: trg_staff_dob_update | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_insert_and_update_today_or_future` | Pass |
| BUS-09 | Missing client/staff DOB permitted | P2 §4.4, TDSM §4 | schema.sql: nullable DOB; trigger WHEN semantics | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_insert_and_update_today_or_future`<br>`tests.schema.test_nullability.NullabilityTests.test_optional_attributes_on_insert` | Pass |
| BUS-10 | Overlapping insert for same vehicle rejected | P2 §4.6 | triggers.sql: trg_hire_overlap_insert | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_overlapping_insert_patterns` | Pass |
| BUS-11 | Start-date update introducing overlap rejected | P2 §4.6 | triggers.sql: trg_hire_overlap_update | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_start_and_end_updates` | Pass |
| BUS-12 | End-date update introducing overlap rejected | P2 §4.6 | triggers.sql: trg_hire_overlap_update | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_start_and_end_updates` | Pass |
| BUS-13 | Vehicle reassignment introducing overlap rejected | P2 §4.6 | triggers.sql: trg_hire_overlap_update | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_vehicle_reassignment` | Pass |
| BUS-14 | Shared boundary dates count as overlap | UIDD §3 | triggers.sql: inclusive <= and >= | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_overlapping_insert_patterns`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_start_and_end_updates` | Pass |
| BUS-15 | Nonoverlapping agreements for same vehicle permitted | P2 §4.6 | triggers.sql: overlap predicate | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_nonoverlapping_and_same_day` | Pass |
| BUS-16 | Overlaps for different vehicles permitted | TDSM §5 | triggers.sql: registrationNumber comparison | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_different_vehicle_can_overlap` | Pass |
| BUS-17 | Overlap checks independent of mileage or temporal status | TDSM §5 | triggers.sql: no status/date-now/mileage filter | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_return_mileage_does_not_affect_overlap` | Pass |
| BUS-18 | Agreement does not conflict with itself | TDSM §5–6 | triggers.sql: hireNumber <> NEW.hireNumber | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_self_exclusion_and_key_change` | Pass |
| BUS-19 | Simultaneous PK and rental attribute updates correctly validated | TDSM §6 | triggers.sql: AFTER UPDATE, NEW.hireNumber | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_self_exclusion_and_key_change` | Pass |
| BUS-20 | Vehicle key cascades preserve rental integrity | UIDD §6, TDSM §11 | schema.sql: ON UPDATE CASCADE; triggers.sql: overlap update | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_vehicle_cascade_with_recursive_triggers_on_and_off` | Pass |
| BUS-21 | Hire agreement deletion remains permitted | UIDD §10 | schema.sql/triggers.sql: no hire deletion prohibition | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_deletion_and_replacement_allowed` | Pass |
| BUS-22 | Valid changes to hire associations permitted | UIDD §10 | schema.sql: FK and domain checks; triggers.sql: overlap | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_vehicle_reassignment`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_deletion_and_replacement_allowed` | Pass |
| BUS-23 | Trigger violation reverses whole offending statement | TDSM §7 | triggers.sql: RAISE(ABORT) | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_abort_preserves_prior_statement_and_reverses_all_rows`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_multirow_insert_aborts_preceding_valid_row`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_row_level_and_statement_rollback` | Pass |
| BUS-24 | Trigger rejection preserves prior successful transaction statements | TDSM §7 | triggers.sql: RAISE(ABORT) | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_abort_preserves_prior_statement_and_reverses_all_rows`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_multirow_insert_aborts_preceding_valid_row`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_row_level_and_statement_rollback` | Pass |
| BUS-25 | Invalid intermediate states in coordinated rental updates rejected | TDSM §8 | triggers.sql: row-level AFTER validation | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_row_level_and_statement_rollback` | Pass |
| BUS-26 | Alternative conflict clauses cannot override explicit trigger ABORT | TDSM §9 | triggers.sql: RAISE(ABORT) | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_conflict_clauses_do_not_override_trigger_abort`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_conflict_clauses_and_ignored_rows` | Pass |
| BUS-27 | Ignored inserts do not activate AFTER INSERT validation | TDSM §2, §9 | triggers.sql: AFTER INSERT timing | `tests.schema.test_dob_triggers.DateOfBirthTriggerTests.test_ignored_insert_does_not_fire_after_trigger`<br>`tests.schema.test_overlap_triggers.OverlapTriggerTests.test_conflict_clauses_and_ignored_rows` | Pass |
| BUS-28 | Replacement cannot bypass referential deletion restrictions | TDSM §10 | schema.sql: ON DELETE RESTRICT | `tests.schema.test_foreign_keys.ForeignKeyTests.test_replace_all_referenced_parents_is_restricted` | Pass |
| BUS-29 | Rejected overlapping replacement restores original agreement | TDSM §10 | triggers.sql: AFTER INSERT and RAISE(ABORT) | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_deletion_and_replacement_allowed` | Pass |
| BUS-30 | Relevant cascades operate under either recursive-trigger configuration | TDSM §11 | schema.sql: FK actions; triggers.sql: AFTER UPDATE | `tests.schema.test_overlap_triggers.OverlapTriggerTests.test_vehicle_cascade_with_recursive_triggers_on_and_off` | Pass |

### Database management requirements

| ID | Requirement | Source | Actual implementation | Executed test methods | Status |
|---|---|---|---|---|---|
| MGT-01 | Each implementation-created connection enables foreign keys | SDSM §10 | database.py: get_connection; all operational modules use helper | `tests.schema.test_database_management.DatabaseManagementTests.test_connection_configuration` | Pass |
| MGT-02 | Foreign key activation verified before returning | SDSM §10 | database.py: PRAGMA readback and failure cleanup | `tests.schema.test_database_management.DatabaseManagementTests.test_connection_configuration`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_failed_foreign_key_verification_closes_connection` | Pass |
| MGT-03 | Schema creation is non-destructive | DML §3 | create_schema.py: create_schema; schema.sql/triggers.sql: IF NOT EXISTS | `tests.schema.test_database_management.DatabaseManagementTests.test_create_repeat_preserves_data` | Pass |
| MGT-04 | Schema creation repeatable without duplicate objects | DML §3 | schema.sql/triggers.sql: IF NOT EXISTS | `tests.schema.test_database_management.DatabaseManagementTests.test_create_repeat_preserves_data` | Pass |
| MGT-05 | Schema creation atomic | DML §5 | create_schema.py: create_schema; database.py: execute_script_transaction | `tests.schema.test_database_management.DatabaseManagementTests.test_creation_rollback` | Pass |
| MGT-06 | Deletion removes all managed tables | DML §4 | create_schema.py: drop_schema; drop_schema.sql | `tests.schema.test_database_management.DatabaseManagementTests.test_drop_repeat_and_file_preservation` | Pass |
| MGT-07 | Associated triggers removed with tables | TDSM §12 | drop_schema.sql: DROP TABLE | `tests.schema.test_database_management.DatabaseManagementTests.test_drop_repeat_and_file_preservation` | Pass |
| MGT-08 | Deletion repeatable for existing database | DML §4 | drop_schema.sql: IF EXISTS | `tests.schema.test_database_management.DatabaseManagementTests.test_drop_repeat_and_file_preservation` | Pass |
| MGT-09 | Schema deletion atomic | DML §5 | create_schema.py: drop_schema; database.py: execute_script_transaction | `tests.schema.test_database_management.DatabaseManagementTests.test_drop_rollback` | Pass |
| MGT-10 | Deletion preserves database file | DML §4 | create_schema.py: drop_schema; drop_schema.sql: no unlink | `tests.schema.test_database_management.DatabaseManagementTests.test_drop_repeat_and_file_preservation` | Pass |
| MGT-11 | Active caller-owned transaction not implicitly committed | DML §5 | database.py: execute_script_transaction rejects in_transaction | `tests.schema.test_database_management.DatabaseManagementTests.test_active_transaction_is_not_committed` | Pass |
| MGT-12 | Failed managed transactions rolled back | DML §5–6 | database.py: execute_script_transaction; populate_database.py: explicit rollback | `tests.schema.test_database_management.DatabaseManagementTests.test_transaction_rollback_and_borrowed_connection`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_creation_rollback`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_drop_rollback`<br>`tests.population.test_population.PopulationTests.test_population_is_atomic` | Pass |
| MGT-13 | Locally owned connections close after success | DML §2 | create_schema.py, populate_database.py, queries.py, inspection.py: closing | `tests.schema.test_database_management.DatabaseManagementTests.test_owned_connection_closed_on_success_and_failure`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_connection_ownership_across_modules` | Pass |
| MGT-14 | Locally owned connections close after failure | DML §2, §6 | same closing contexts; database.py: initialization failure cleanup | `tests.schema.test_database_management.DatabaseManagementTests.test_owned_connection_closed_on_success_and_failure`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_connection_ownership_across_modules`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_failed_foreign_key_verification_closes_connection` | Pass |
| MGT-15 | Failures propagate rather than silently suppressed | DML §6 | database.py and operational modules: native exceptions | `tests.schema.test_database_management.DatabaseManagementTests.test_transaction_rollback_and_borrowed_connection`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_connection_ownership_across_modules`<br>`tests.population.test_population.PopulationTests.test_population_is_atomic` | Pass |
| MGT-16 | Read-only connections reject writes | DML §1 | database.py: mode=ro | `tests.schema.test_database_management.DatabaseManagementTests.test_read_only`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_operational_connection_modes` | Pass |
| MGT-17 | Non-creation operations cannot create missing files | DML §8 | database.py: rw/ro; operational modules select modes | `tests.schema.test_database_management.DatabaseManagementTests.test_missing_file_and_directory`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_operations_do_not_create_missing_files`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_operational_connection_modes` | Pass |
| MGT-18 | Explicit creation can establish missing database file | DML §8 | create_schema.py: mode=rwc | `tests.schema.test_database_management.DatabaseManagementTests.test_missing_file_and_directory`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_operational_connection_modes` | Pass |
| MGT-19 | Missing parent directories not automatically created | DML §8 | database.py: Path.as_uri; no mkdir | `tests.schema.test_database_management.DatabaseManagementTests.test_missing_file_and_directory` | Pass |
| MGT-20 | Default database identity independent of working directory | DML §8 | database.py: PROJECT_ROOT derived from __file__; absolute DB_PATH | `tests.schema.test_database_management.DatabaseManagementTests.test_project_relative_paths` | Pass |
| MGT-21 | Explicit database path overrides respected | DML §8 | database.py and operational functions: db_path forwarding | `tests.schema.test_database_management.DatabaseManagementTests.test_project_relative_paths`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_uri_sensitive_paths`<br>`tests.queries.test_queries.QueryTests.test_vehicles_at_outlet`<br>`tests.population.test_population.PopulationTests.test_counts_and_integrity` | Pass |
| MGT-22 | URI-sensitive paths handled correctly | DML §1 | database.py: Path.resolve().as_uri() | `tests.schema.test_database_management.DatabaseManagementTests.test_uri_sensitive_paths` | Pass |
| MGT-23 | Inspection does not modify database contents | DML §7 | inspection.py: read-only connections and SELECT/PRAGMA | `tests.schema.test_database_management.DatabaseManagementTests.test_inspection_read_only`<br>`tests.schema.test_database_management.DatabaseManagementTests.test_operational_connection_modes` | Pass |

## 4. Deliberate scope limitations

| ID | Limitation | Source |
|---|---|---|
| SCP-01 | Comprehensive telephone number validity is not guaranteed. | UIDD §2 |
| SCP-02 | Real-world identifier equivalence is not guaranteed beyond adopted comparison convention. | UIDD §7 |
| SCP-03 | Full Unicode whitespace classification is not performed. | UIDD §8 |
| SCP-04 | Historical immutability against authorized modification/deletion is not guaranteed. | UIDD §10 |
| SCP-05 | Rental retrieval uses intended starts strictly before the current UTC date; actual commencement, fulfillment and completion are not guaranteed. | UIDD §12 |
| SCP-06 | Exact monetary arithmetic and currency management are not provided. | UIDD §14 |
| SCP-07 | Exact arbitrary numeric input representation preservation is not guaranteed. | SDSM §2 |
| SCP-08 | Protection against deliberate database tampering is not provided. | SDSM §10 |
| SCP-09 | Schema migration and reconciliation are not provided. | SDSM §1 |
| SCP-10 | System clock management is outside scope. | TDSM §4 |
| SCP-11 | Coordinated modifications requiring invalid intermediate states are unsupported. | TDSM §8 |
| SCP-12 | Advanced concurrency and lock contention management are outside scope. | TDSM §8 |
| SCP-13 | Retroactive validation of inconsistent preexisting data is outside scope. | TDSM §8 |
| SCP-14 | Alternative conflict policies and UPSERT are not generated by the application. | TDSM §9 |
| SCP-15 | Explicit indexing and performance optimization are outside scope. | SDSM §11 |
| SCP-16 | Filesystem operations are not covered by database transaction rollback. | DML §5 |
| SCP-17 | Persistent demonstration state is unnecessary. | DEMO §2 |

These are boundaries, not 17 additional guarantees. Representative checks include `tests.schema.test_structure.StructureTests.test_implicit_indexes_only`, `tests.schema.test_numeric_domains.NumericDomainTests.test_nan_storage_semantics`, the historical agreement tests, and demo reset tests. They are not included in the 97-requirement denominator.

## 5. Part 3 requirements

| ID | Requirement | Evidence / implementation | Status |
|---|---|---|---|
| P3-01 | Complete schema and identified constraints | STR, DOM and BUS rows; `sql/` | Pass for tested scenarios |
| P3-02 | At least five tuples per relation | `tests.population.test_population.PopulationTests.test_counts_and_integrity` (26 total); atomicity and repeat-population tests also pass | Pass |
| P3-03 | Five embedded SQL transactions | `src/queries.py`: QUERY_1–QUERY_5; `tests.queries.test_queries.QueryTests`: test_vehicles_at_outlet, test_client_hire_agreements, test_staff_at_outlet, test_vehicle_hire_agreements, test_daily_rental_rate, test_parameters_and_case_insensitive_lookup; additional exact-row tests: test_all_existing_outlets_vehicle_results, test_all_existing_clients_agreement_results, test_all_existing_outlets_staff_results, test_all_existing_vehicles_agreement_results, test_all_existing_vehicles_rate_results | Pass |
| P3-04 | Table contents queries in code | `src/inspection.py`: TABLE_QUERIES; `tests.test_demo.DemoTests.test_screenshot_sequence` confirms all five executed SQL strings appear in demonstration output | Pass |
| P3-05 | Screenshots in final report for each implementation portion | All 13 original demonstration screenshots are embedded in Figures 1–13, covering schema creation, population and five queries. Nine supplemental SQL-source renderings (Figures 1a–1i) bring the total to 22 evidence images. Screenshot sequence and schema metadata tests also pass; these tests do not generate the supplemental images. | Satisfied |
| P3-06 | Three project reports in repository | The supplied repository archive was assessed as containing `REPORTS/part1.pdf`, `REPORTS/part2.pdf` and `REPORTS/part3.pdf`. | Satisfied |
| P3-07 | Project README in repository | The supplied archive contains `README.md`; the operator confirms correction of contributor names and all three report links. | Satisfied |
| P3-08 | Repository URL in final report | Page 1 of `REPORTS/part3.pdf` includes the GitHub repository URL; the operator confirms that the URL is accessible. | Satisfied |
| P3-09 | Group completion | Group coordination and submission review | Not verified |

### Rental-history query requirements (additional to the original 97)

| ID | Requirement | Implementation | Verification | Status |
|---|---|---|---|---|
| QRY-01 | Queries 2 and 4 exclude agreements starting today or later (UTC). | `src/queries.py`: `h.hireStartDate < date('now')` | `tests.queries.test_queries.QueryTests.test_rental_history_date_boundary_and_return_mileage` and exact-row tests for all seeded identifiers | Pass |
| QRY-02 | Queries 2 and 4 include matching agreements with past intended starts regardless of end date or return mileage; no claim of actual completion. | `src/queries.py`: no end-date or mileage filter; `src/demo.py`: explicit qualification | `tests.queries.test_queries.QueryTests.test_rental_history_date_boundary_and_return_mileage`; `tests.test_demo.DemoTests.test_rental_history_presentation` | Pass |

The original 97 identifiers are retained; these two query-specific requirements are tracked separately. Eight deliberate query mutations (removing the date filter, including today, substituting the end date, or requiring return mileage, for each of Queries 2 and 4) were detected by the query suite. The demonstration still uses 26 fixed sample records; history results are relative to the current UTC date, not permanently time-invariant.

## 6. Reproducing the verification

Extract the final `src.zip`, `sql.zip` and `tests.zip` into the repository root, or use the corresponding directories in the submitted repository, then run:

```bash
python3 -m unittest discover -s tests -v
```

The suite uses isolated temporary databases. The reference run was repeated from a clean extraction during documentation consolidation and all 88 tests passed; the earlier execution log `rtm_test_results_history.txt` is a separate verification artifact, not part of this documentation archive. Screenshot mode tests verify the output sequence using simulated Enter presses; they do not create or visually inspect screenshots. The 13 actual demonstration screenshots and nine supplemental SQL-source renderings are included in the final report. Publication of this revised report and documentation on GitHub remains to be confirmed.

### Final archive fingerprints (SHA-256)

These identify the exact archives reviewed, not uninspected local modifications.

- `src.zip`: `5dbf7664d1cd3321abaa0163a0add096bfe1b240c4bcad3f188797a4366c300d`
- `sql.zip`: `f472bf296a6d2bc7d3898694e9f927c45d615463a31d23794865c3b570e14d41`
- `tests.zip`: `0424473421bf19919d911b3c733cfd0a84ea6bcfa0e153d31c4aac118b71cb1a`

## 7. Local demonstration evidence

The supplied terminal output for `python3 -m src.demo` reports successful completion. The five relations were initially empty; the population yielded Outlet 5, Vehicle 5, Client 5, HireAgreement 6 and Staff 5. Query results for the predetermined parameters were: Q1 O001 → V001 and V002; Q2 C001 → H001 and H003; Q3 O001 → S001 and S002; Q4 V001 → H001 and H002; Q5 V001 → 45.0. H006 was present in HireAgreement and excluded from both historical retrieval results as expected. This confirms the local end-to-end demonstration, not exhaustive verification of every possible input.

The final report and supplied repository archive have been reviewed; P3-05 through P3-08 are satisfied. The operator confirms that the repository URL is accessible, the README links and contributor names have been corrected, and .gitignore is present. Publication of this revised report and documentation, and group participation, remain unverified. See [DEMO](../DEMO.md), [POP](../population/POP.md) and [query documentation](../queries/queries.md).
