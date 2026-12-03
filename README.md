# CSC423 Group Project - Reliable Rentals

Database implementation for the Reliable Rentals case study using Python and SQLite.

## Folder Structure

- `docs/part1/` - Part 1 report (conceptual design)
- `docs/part2/` - Part 2 report (logical design and 3NF)
- `docs/part3/` - Part 3 report and database screenshots
- `src/` - Python embedded SQL scripts
- `tests/` - Schema and constraint tests

## Tables

1. `Outlet` (`outletNumber` PK, `address`, `phoneNumber`, `faxNumber`)
2. `Vehicle` (`registrationNumber` PK, `model`, `make`, `engineSize`, `capacity`, `currentMileage`, `dailyHireRate`, `outletNumber` FK)
3. `Client` (`clientNumber` PK, `firstName`, `lastName`, `homeAddress`, `phoneNumber`, `dateOfBirth`, `drivingLicenseNumber` UNIQUE)
4. `HireAgreement` (`hireNumber` PK, `clientNumber` FK, `registrationNumber` FK, `hireStartDate`, `hireEndDate`, `mileageBeforeHire`, `mileageAfterHire`)
5. `Staff` (`staffNumber` PK, `firstName`, `lastName`, `homeAddress`, `homePhoneNumber`, `dateOfBirth`, `sex`, `dateJoined`, `jobTitle`, `salary`, `outletNumber` FK)

## How to Run

Requires Python 3.

Create the database and print the schema summary:

```bash
python src/create_schema.py
```

Run tests:

```bash
python -m unittest discover -s tests -v
```
