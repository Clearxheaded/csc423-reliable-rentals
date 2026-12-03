# CSC423 Group Project — Reliable Rentals Database

Database design and SQLite embedded SQL implementation (Python + `sqlite3`) for the **Reliable Rentals** case study.

## Repository Structure

```text
csc423-reliable-rentals/
├── docs/
│   ├── part1/          # Part 1 submission (Conceptual Design - report.docx)
│   ├── part2/          # Part 2 submission (Logical Design & 3NF - final.pdf)
│   └── part3/          # Part 3 submission (Implementation report & screenshots)
├── src/
│   └── create_schema.py  # Part 3.1: Embedded SQL schema creation & constraint verification
├── README.md
└── .gitignore
```

## Database Schema Overview

Normalized to Third Normal Form (3NF) from Part 2:

1. **`Outlet`** (`outletNumber` PK, `address`, `phoneNumber`, `faxNumber`)
2. **`Vehicle`** (`registrationNumber` PK, `model`, `make`, `engineSize`, `capacity`, `currentMileage`, `dailyHireRate`, `outletNumber` FK → `Outlet`)
3. **`Client`** (`clientNumber` PK, `firstName`, `lastName`, `homeAddress`, `phoneNumber`, `dateOfBirth`, `drivingLicenseNumber` AK/UNIQUE)
4. **`HireAgreement`** (`hireNumber` PK, `clientNumber` FK → `Client`, `registrationNumber` FK → `Vehicle`, `hireStartDate`, `hireEndDate`, `mileageBeforeHire`, `mileageAfterHire`)
5. **`Staff`** (`staffNumber` PK, `firstName`, `lastName`, `homeAddress`, `homePhoneNumber`, `dateOfBirth`, `sex`, `dateJoined`, `jobTitle`, `salary`, `outletNumber` FK → `Outlet`)

### Implemented Constraints
- **Primary Keys** & **Foreign Keys** (`ON DELETE RESTRICT ON UPDATE CASCADE` to preserve rental history and outlet assignments)
- **Alternate Key** (`UNIQUE` on `Client.drivingLicenseNumber`)
- **Required Data (`NOT NULL`)** on all mandatory attributes identified in Part 2
- **Domain Constraints (`CHECK`)**: positive `dailyHireRate`, `capacity`, `engineSize`; non-negative `currentMileage`, `mileageBeforeHire`, `salary`; `mileageAfterHire >= mileageBeforeHire` when provided; `hireEndDate >= hireStartDate`; valid `sex` codes (`'M'`, `'F'`, `'O'`); valid ISO-8601 dates (`YYYY-MM-DD`)
- **Business Rule Triggers**:
  - Prevents overlapping `HireAgreement` date ranges for the same vehicle
  - Enforces `dateOfBirth < date('now')` for `Client` and `Staff`

## Getting Started

Requires **Python 3.10+** (uses built-in `sqlite3`).

### Create & Verify the Database Schema (Part 3.1)

```bash
python src/create_schema.py
```

This creates `reliable_rentals.db` in the project root, builds all tables and triggers with `PRAGMA foreign_keys = ON`, and prints the created tables, columns, foreign keys, and triggers for verification.
