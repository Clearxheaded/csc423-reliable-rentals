"""Predetermined fictional records and atomic sample data insertion."""

from contextlib import closing

from .database import DB_PATH, get_connection

# Explicit column lists make the seed independent of physical column ordering.
# All names, addresses, identifiers and telephone numbers are demonstration data.
OUTLETS = (
    ("O001", "10 Demo St, Miami", "+13055550101", "+13055550102"),
    ("O002", "20 Demo St, Tampa", "+18135550101", None),
    ("O003", "30 Demo St, Orlando", "+14075550101", None),
    ("O004", "40 Demo St, Naples", "+12395550101", None),
    ("O005", "50 Demo St, Key West", None, None),
)
CLIENTS = (
    ("C001", "Ana", "Diaz", "1 Sample St", "+13055550111", "1992-04-12", "DL001"),
    ("C002", "Leo", "Park", "2 Sample St", "+13055550112", "1988-07-23", "DL002"),
    ("C003", "Mia", "Reed", "3 Sample St", None, "1996-02-29", "DL003"),
    ("C004", "Omar", "Ali", None, "+13055550114", None, "DL004"),
    ("C005", "Sam", "Lee", "5 Sample St", None, "1990-10-05", "DL005"),
)
VEHICLES = (
    ("V001", "Corolla", "Toyota", 1.8, 5, 32500, 45.0, "O001"),
    ("V002", "Civic", "Honda", 2.0, 5, 21000, 50.0, "O001"),
    ("V003", "Escape", "Ford", 1.5, 5, 28000, 65.0, "O002"),
    ("V004", "CX-5", "Mazda", 2.5, 5, 18000, 70.0, "O003"),
    ("V005", "Soul", "Kia", 2.0, 5, 15000, 42.0, "O004"),
)
STAFF = (
    ("S001", "Eva", "Cruz", "11 Sample St", "+13055550121", "1985-05-01", "F", "2020-01-15", "Manager", 62000.0, "O001"),
    ("S002", "Ian", "Cole", "12 Sample St", None, "1995-08-18", "M", "2022-03-01", "Agent", 38000.0, "O001"),
    ("S003", "Ari", "Kim", None, None, None, "O", "2023-06-01", "Agent", 39500.0, "O002"),
    ("S004", "Noa", "Gray", "14 Sample St", None, "1991-11-08", "F", "2021-09-10", "Manager", 59000.0, "O003"),
    ("S005", "Max", "Fox", "15 Sample St", None, "1989-03-17", "M", "2024-02-01", "Technician", 44000.0, "O004"),
)
# Inclusive intervals do not overlap for the same vehicle. Multiple agreements
# for C001 and V001 exercise the two agreement retrieval queries.
HIRE_AGREEMENTS = (
    ("H001", "C001", "V001", "2025-01-10", "2025-01-13", 31000, 31300),
    ("H002", "C002", "V001", "2025-01-14", "2025-01-17", 31300, 31750),
    ("H003", "C001", "V002", "2025-02-01", "2025-02-05", 20000, 20400),
    ("H004", "C003", "V003", "2025-02-01", "2025-02-02", 27000, 27100),
    ("H005", "C004", "V004", "2025-03-01", "2025-03-01", 18000, None),
    ("H006", "C001", "V001", "2099-04-01", "2099-04-03", 32500, None),
)

INSERT_BATCHES = (
    ("""INSERT INTO Outlet (outletNumber, address, phoneNumber, faxNumber)
         VALUES (?, ?, ?, ?);""", OUTLETS),
    ("""INSERT INTO Client (clientNumber, firstName, lastName, homeAddress,
                            phoneNumber, dateOfBirth, drivingLicenseNumber)
         VALUES (?, ?, ?, ?, ?, ?, ?);""", CLIENTS),
    ("""INSERT INTO Vehicle (registrationNumber, model, make, engineSize,
                             capacity, currentMileage, dailyHireRate, outletNumber)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?);""", VEHICLES),
    ("""INSERT INTO Staff (staffNumber, firstName, lastName, homeAddress,
                           homePhoneNumber, dateOfBirth, sex, dateJoined,
                           jobTitle, salary, outletNumber)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);""", STAFF),
    ("""INSERT INTO HireAgreement (hireNumber, clientNumber, registrationNumber,
                                   hireStartDate, hireEndDate, mileageBeforeHire,
                                   mileageAfterHire)
         VALUES (?, ?, ?, ?, ?, ?, ?);""", HIRE_AGREEMENTS),
)


def populate_database(db_path=DB_PATH) -> None:
    """Insert all sample tuples atomically; do not implicitly reset the schema."""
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
