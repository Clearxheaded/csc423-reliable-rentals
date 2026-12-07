import sqlite3
from tests.base import SeededTestCase

class AlternateKeyTests(SeededTestCase):
    def test_duplicate_license(self):  # STR-05
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'Client.drivingLicenseNumber'):
            self.insert('Client', clientNumber='C2')
        self.insert('Client', clientNumber='C2', drivingLicenseNumber='L2')
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'Client.drivingLicenseNumber'):
            self.conn.execute("UPDATE Client SET drivingLicenseNumber='L1' WHERE clientNumber='C2'")

    def test_null_license(self):
        self.assert_invalid('Client', 'drivingLicenseNumber', None, expected='NOT NULL constraint failed: Client.drivingLicenseNumber')
