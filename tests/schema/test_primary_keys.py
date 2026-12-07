import sqlite3
from tests.base import SeededTestCase, ROWS, KEYS

class PrimaryKeyTests(SeededTestCase):
    def test_duplicate_primary_keys(self):  # STR-03
        for table in ROWS:
            with self.subTest(table=table):
                changes = {'drivingLicenseNumber':'L2'} if table == 'Client' else {}
                if table == 'HireAgreement':
                    changes.update(hireStartDate='2025-03-01', hireEndDate='2025-03-02')
                with self.assertRaisesRegex(sqlite3.IntegrityError, f'{table}.{KEYS[table]}'):
                    self.insert(table, **changes)

    def test_null_primary_keys(self):  # STR-04
        for table, key in KEYS.items():
            self.assert_invalid(table, key, None, expected=f"NOT NULL constraint failed: {table}.{key}")

    def test_duplicate_primary_key_updates(self):
        for table, key in KEYS.items():
            with self.subTest(table=table), self.isolated():
                changes = {key:'OTHER'}
                if table == 'Client':
                    changes['drivingLicenseNumber']='L2'
                if table == 'HireAgreement':
                    changes.update(hireStartDate='2025-03-01',hireEndDate='2025-03-02')
                self.insert(table, **changes)
                with self.assertRaisesRegex(sqlite3.IntegrityError,f'{table}.{key}'):
                    self.conn.execute(f'UPDATE {table} SET {key}=? WHERE {key}=?',(ROWS[table][key],'OTHER'))
