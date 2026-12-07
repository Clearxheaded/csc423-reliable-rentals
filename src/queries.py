"""The five Part 2.C retrieval transactions, expressed as embedded SQL."""

from contextlib import closing

from .database import DB_PATH, get_connection

QUERY_1 = """SELECT o.outletNumber, v.registrationNumber, v.make, v.model
FROM Outlet AS o
JOIN Vehicle AS v ON v.outletNumber = o.outletNumber
WHERE o.outletNumber = ?
ORDER BY v.registrationNumber;"""

# Queries 2 and 4 return one row per matching agreement, not verified
# completed rentals. Only intended start dates strictly before the current
# UTC date qualify; return mileage and intended end date do not filter (UIDD §12).
QUERY_2 = """SELECT h.hireNumber, c.clientNumber, v.registrationNumber, v.make, v.model,
       h.hireStartDate, h.hireEndDate, h.mileageBeforeHire, h.mileageAfterHire
FROM Client AS c
JOIN HireAgreement AS h ON h.clientNumber = c.clientNumber
JOIN Vehicle AS v ON v.registrationNumber = h.registrationNumber
WHERE c.clientNumber = ?
  AND h.hireStartDate < date('now')
ORDER BY h.hireStartDate, h.hireNumber;"""

QUERY_3 = """SELECT o.outletNumber, s.staffNumber, s.firstName, s.lastName, s.jobTitle
FROM Outlet AS o
JOIN Staff AS s ON s.outletNumber = o.outletNumber
WHERE o.outletNumber = ?
ORDER BY s.staffNumber;"""

QUERY_4 = """SELECT h.hireNumber, v.registrationNumber, c.clientNumber,
       c.firstName, c.lastName, h.hireStartDate, h.hireEndDate,
       h.mileageBeforeHire, h.mileageAfterHire
FROM Vehicle AS v
JOIN HireAgreement AS h ON h.registrationNumber = v.registrationNumber
JOIN Client AS c ON c.clientNumber = h.clientNumber
WHERE v.registrationNumber = ?
  AND h.hireStartDate < date('now')
ORDER BY h.hireStartDate, h.hireNumber;"""

QUERY_5 = """SELECT registrationNumber, make, model, dailyHireRate
FROM Vehicle
WHERE registrationNumber = ?
ORDER BY registrationNumber;"""


def _retrieve(sql, parameter, db_path):
    """Return (column names, rows), including headers for an empty result."""
    with closing(get_connection(db_path, mode="ro")) as conn:
        cursor = conn.execute(sql, (parameter,))
        columns = tuple(item[0] for item in cursor.description)
        return columns, cursor.fetchall()


def vehicles_at_outlet(outlet_number, db_path=DB_PATH):
    return _retrieve(QUERY_1, outlet_number, db_path)


def client_hire_agreements(client_number, db_path=DB_PATH):
    return _retrieve(QUERY_2, client_number, db_path)


def staff_at_outlet(outlet_number, db_path=DB_PATH):
    return _retrieve(QUERY_3, outlet_number, db_path)


def vehicle_hire_agreements(registration_number, db_path=DB_PATH):
    return _retrieve(QUERY_4, registration_number, db_path)


def daily_rental_rate(registration_number, db_path=DB_PATH):
    return _retrieve(QUERY_5, registration_number, db_path)
