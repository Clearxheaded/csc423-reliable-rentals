import sqlite3
from tests.base import SeededTestCase

RELATIONSHIPS = [('Vehicle','outletNumber','Outlet','outletNumber'), ('Staff','outletNumber','Outlet','outletNumber'), ('HireAgreement','clientNumber','Client','clientNumber'), ('HireAgreement','registrationNumber','Vehicle','registrationNumber')]

class ForeignKeyTests(SeededTestCase):
    def test_fk_definitions(self):
        for child, fk, parent, pk in RELATIONSHIPS:
            with self.subTest(child=child, fk=fk):
                rows = self.conn.execute('SELECT * FROM pragma_foreign_key_list(?)', (child,)).fetchall()
                self.assertIn((parent,fk,pk,'CASCADE','RESTRICT'), [r[2:7] for r in rows])

    def test_missing_parent(self):  # STR-08
        for child,fk,_,_ in RELATIONSHIPS:
            self.assert_invalid(child,fk,'MISSING',expected='FOREIGN KEY constraint failed')

    def test_restrict_delete(self):  # STR-09
        for parent in ('Outlet','Client','Vehicle'):
            with self.subTest(parent=parent), self.assertRaisesRegex(sqlite3.IntegrityError,'FOREIGN KEY'):
                self.conn.execute(f'DELETE FROM {parent}')

    def test_cascade_key_update(self):  # STR-10, BUS-20
        for child,fk,parent,pk in RELATIONSHIPS:
            with self.subTest(child=child,fk=fk), self.isolated():
                self.conn.execute(f'UPDATE {parent} SET {pk} = ?', ('CHANGED',))
                self.assertEqual(self.conn.execute(f'SELECT {fk} FROM {child}').fetchone(), ('CHANGED',))
                self.assertEqual(self.conn.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_unreferenced_entity_can_be_deleted(self):
        self.insert('Client', clientNumber='C2',drivingLicenseNumber='L2')
        self.conn.execute("DELETE FROM Client WHERE clientNumber='C2'")
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM Client').fetchone(), (1,))

    def test_replace_referenced_parent_is_restricted(self):  # BUS-28
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'FOREIGN KEY'):
            self.conn.execute("INSERT OR REPLACE INTO Outlet(outletNumber,address) VALUES ('O1','Replacement')")
        self.assertEqual(self.conn.execute('SELECT address FROM Outlet').fetchone(), ('Test outlet',))

    def test_each_relationship_independently_restricts_deletion(self):
        for child,fk,parent,pk in RELATIONSHIPS:
            with self.subTest(child=child,fk=fk), self.isolated():
                if parent=='Outlet':
                    self.conn.execute('DELETE FROM HireAgreement')
                    self.conn.execute('DELETE FROM '+('Staff' if child=='Vehicle' else 'Vehicle'))
                with self.assertRaisesRegex(sqlite3.IntegrityError,'FOREIGN KEY'):
                    self.conn.execute(f'DELETE FROM {parent}')
                self.assertEqual(self.conn.execute(f'SELECT COUNT(*) FROM {parent}').fetchone(),(1,))

    def test_replace_all_referenced_parents_is_restricted(self):
        from tests.base import ROWS
        for parent in ('Outlet','Client','Vehicle'):
            with self.subTest(parent=parent):
                row=ROWS[parent]
                with self.assertRaisesRegex(sqlite3.IntegrityError,'FOREIGN KEY'):
                    self.conn.execute(f"INSERT OR REPLACE INTO {parent} ({','.join(row)}) VALUES ({','.join('?' for _ in row)})",tuple(row.values()))
                self.assertEqual(self.conn.execute(f'SELECT * FROM {parent}').fetchone(),tuple(row.values()))
        # The alternate key can also cause REPLACE to attempt deletion.
        with self.assertRaisesRegex(sqlite3.IntegrityError,'FOREIGN KEY'):
            self.conn.execute("INSERT OR REPLACE INTO Client(clientNumber,firstName,lastName,drivingLicenseNumber) VALUES ('C2','New','Client','L1')")
