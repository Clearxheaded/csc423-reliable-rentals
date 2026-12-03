"""Unit tests verifying schema creation and all integrity constraints."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.create_schema import create_schema, get_connection


class TestReliableRentalsSchema(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_reliable_rentals.db"
        create_schema(self.db_path, reset=True)
        self.conn = get_connection(self.db_path)

        # Seed minimal valid parent rows for constraint tests
        self.conn.execute(
            "INSERT INTO Outlet VALUES ('O001', '100 Main St', '555-0100', '555-0101')"
        )
        self.conn.execute(
            "INSERT INTO Vehicle VALUES ('REG001', 'Civic', 'Honda', 2.0, 5, 12000, 45.0, 'O001')"
        )
        self.conn.execute(
            "INSERT INTO Client VALUES ('C001', 'Alice', 'Smith', '10 Oak Ave', '555-0200', '1995-04-12', 'DL-1001')"
        )
        self.conn.execute(
            "INSERT INTO Staff VALUES ('S001', 'Bob', 'Jones', '20 Pine Rd', '555-0300', '1988-09-01', 'M', '2020-01-15', 'Manager', 65000.0, 'O001')"
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp_dir.cleanup()

    def test_tables_and_triggers_exist(self) -> None:
        tables = {
            row[0]
            for row in self.conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        self.assertEqual(
            tables, {"Outlet", "Vehicle", "Client", "HireAgreement", "Staff"}
        )

        triggers = {
            row[0]
            for row in self.conn.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger'"
            ).fetchall()
        }
        self.assertEqual(
            triggers,
            {
                "trg_client_dob_insert",
                "trg_client_dob_update",
                "trg_staff_dob_insert",
                "trg_staff_dob_update",
                "trg_hire_no_overlap_insert",
                "trg_hire_no_overlap_update",
            },
        )

    def test_alternate_key_unique_driving_license(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Client VALUES ('C002', 'Jane', 'Doe', '11 Oak Ave', '555-0201', '1992-01-01', 'DL-1001')"
            )

    def test_foreign_key_restrict_on_delete(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("DELETE FROM Outlet WHERE outletNumber = 'O001'")

        self.conn.execute(
            "INSERT INTO HireAgreement VALUES ('H001', 'C001', 'REG001', '2026-11-10', '2026-11-15', 12000, NULL)"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("DELETE FROM Client WHERE clientNumber = 'C001'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "DELETE FROM Vehicle WHERE registrationNumber = 'REG001'"
            )

    def test_domain_check_constraints(self) -> None:
        # Negative dailyHireRate
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Vehicle VALUES ('REG002', 'Corolla', 'Toyota', 1.8, 5, 5000, 0, 'O001')"
            )
        # Non-positive capacity
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Vehicle VALUES ('REG002', 'Corolla', 'Toyota', 1.8, 0, 5000, 40.0, 'O001')"
            )
        # Negative salary
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Staff VALUES ('S002', 'Eve', 'Lee', NULL, NULL, '1990-05-05', 'F', '2022-03-01', 'Clerk', -100, 'O001')"
            )
        # Invalid sex code
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Staff VALUES ('S002', 'Eve', 'Lee', NULL, NULL, '1990-05-05', 'Z', '2022-03-01', 'Clerk', 30000, 'O001')"
            )
        # hireEndDate earlier than hireStartDate
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO HireAgreement VALUES ('H001', 'C001', 'REG001', '2026-11-15', '2026-11-10', 12000, 12100)"
            )
        # mileageAfterHire less than mileageBeforeHire
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO HireAgreement VALUES ('H001', 'C001', 'REG001', '2026-11-10', '2026-11-15', 12000, 11999)"
            )

    def test_dob_trigger(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Client VALUES ('C002', 'Future', 'Kid', NULL, NULL, '2099-01-01', 'DL-9999')"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Staff VALUES ('S002', 'Future', 'Hire', NULL, NULL, '2099-01-01', 'M', '2025-01-01', 'Clerk', 35000, 'O001')"
            )

    def test_overlapping_hire_trigger(self) -> None:
        self.conn.execute(
            "INSERT INTO HireAgreement VALUES ('H001', 'C001', 'REG001', '2026-11-10', '2026-11-15', 12000, NULL)"
        )
        # Overlapping range (Nov 12 - Nov 18) must fail
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO HireAgreement VALUES ('H002', 'C001', 'REG001', '2026-11-12', '2026-11-18', 12000, NULL)"
            )
        # Non-overlapping range (Nov 16 - Nov 20) must succeed
        self.conn.execute(
            "INSERT INTO HireAgreement VALUES ('H002', 'C001', 'REG001', '2026-11-16', '2026-11-20', 12200, 12450)"
        )


if __name__ == "__main__":
    unittest.main()
