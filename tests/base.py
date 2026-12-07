"""Isolated database fixtures; never access the default demonstration database."""
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from src.create_schema import create_schema
from src.database import get_connection

# Independent, valid fixture rows, not the demonstration population.
ROWS = {
    'Outlet': dict(outletNumber='O1', address='Test outlet', phoneNumber='+1', faxNumber='+2'),
    'Client': dict(clientNumber='C1', firstName='Test', lastName='Client', homeAddress='Home', phoneNumber='+3', dateOfBirth='1990-01-01', drivingLicenseNumber='L1'),
    'Vehicle': dict(registrationNumber='V1', model='Model', make='Make', engineSize=2.0, capacity=4, currentMileage=100, dailyHireRate=20.0, outletNumber='O1'),
    'Staff': dict(staffNumber='S1', firstName='Test', lastName='Staff', homeAddress='Home', homePhoneNumber='+4', dateOfBirth='1990-01-01', sex='O', dateJoined='2020-01-01', jobTitle='Agent', salary=100.0, outletNumber='O1'),
    'HireAgreement': dict(hireNumber='H1', clientNumber='C1', registrationNumber='V1', hireStartDate='2025-01-10', hireEndDate='2025-01-15', mileageBeforeHire=10, mileageAfterHire=20),
}
KEYS = {table: next(iter(row)) for table, row in ROWS.items()}
OPTIONAL = {
    'Outlet': ('phoneNumber','faxNumber'),
    'Client': ('homeAddress','phoneNumber','dateOfBirth'),
    'Vehicle': ('engineSize','capacity','currentMileage'),
    'Staff': ('homeAddress','homePhoneNumber','dateOfBirth','dateJoined','salary'),
    'HireAgreement': ('mileageAfterHire',),
}
IDENTIFIERS = {
    'Outlet': ('outletNumber',), 'Client': ('clientNumber','drivingLicenseNumber'),
    'Vehicle': ('registrationNumber','outletNumber'), 'Staff': ('staffNumber','outletNumber'),
    'HireAgreement': ('hireNumber','clientNumber','registrationNumber'),
}

class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db_path = Path(tmp.name) / 'test.db'
        create_schema(self.db_path)
        self.conn = get_connection(self.db_path)
        self.addCleanup(self.conn.close)

    def insert(self, table, **changes):
        row = dict(ROWS[table], **changes)
        columns = ', '.join(row)
        marks = ', '.join('?' for _ in row)
        return self.conn.execute(f'INSERT INTO {table} ({columns}) VALUES ({marks})', tuple(row.values()))

    def update(self, table, column, value):
        return self.conn.execute(f'UPDATE {table} SET {column} = ?', (value,))

    @contextmanager
    def isolated(self):
        """Restore fixture state after a subtest, including successful mutations."""
        self.conn.execute('SAVEPOINT test_case')
        try:
            yield
        finally:
            self.conn.execute('ROLLBACK TO test_case')
            self.conn.execute('RELEASE test_case')

    def assert_invalid(self, table, column, value, *, expected=None):
        # Exercise both INSERT and UPDATE; all unrelated inputs remain valid.
        with self.subTest(table=table, column=column, value=value, operation='update'), self.isolated():
            with (self.assertRaisesRegex(sqlite3.IntegrityError, expected) if expected else self.assertRaises(sqlite3.IntegrityError)):
                self.update(table, column, value)
        with self.subTest(table=table, column=column, value=value, operation='insert'), self.isolated():
            key = KEYS[table]
            # A fresh key, and independent alternate key or rental vehicle,
            # ensure the invalid input is not masked by uniqueness/overlap.
            changes = {key: 'NEW1'}
            if table == 'Client':
                changes['drivingLicenseNumber'] = 'NEWLICENSE'
            if table == 'HireAgreement':
                self.insert('Vehicle', registrationNumber='V2')
                changes['registrationNumber'] = 'V2'
                changes.update(hireStartDate='2025-02-01', hireEndDate='2025-02-05')
            changes[column] = value
            with (self.assertRaisesRegex(sqlite3.IntegrityError, expected) if expected else self.assertRaises(sqlite3.IntegrityError)):
                self.insert(table, **changes)

    def assert_valid_update(self, table, column, value):
        with self.subTest(table=table, column=column, value=value), self.isolated():
            self.update(table, column, value)
            actual = self.conn.execute(f'SELECT {column} FROM {table}').fetchone()[0]
            self.assertEqual(actual, value)

class SeededTestCase(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        for table in ROWS:
            self.insert(table)
