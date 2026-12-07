import sqlite3
from tests.base import SeededTestCase

class OverlapTriggerTests(SeededTestCase):
    def setUp(self):
        super().setUp()
        self.insert('Vehicle',registrationNumber='V2')
        self.insert('Client',clientNumber='C2',drivingLicenseNumber='L2')

    def hire(self, key='H2', start='2025-01-16', end='2025-01-20', vehicle='V1', **changes):
        self.insert('HireAgreement',hireNumber=key,hireStartDate=start,hireEndDate=end,registrationNumber=vehicle,**changes)

    def test_overlapping_insert_patterns(self):  # BUS-10,14
        for start,end in [('2025-01-09','2025-01-10'),('2025-01-15','2025-01-16'),('2025-01-11','2025-01-12'),('2025-01-09','2025-01-16'),('2025-01-10','2025-01-15')]:
            with self.subTest(start=start,end=end), self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
                self.hire(start=start,end=end)

    def test_nonoverlapping_and_same_day(self):  # BUS-04,15
        self.hire(start='2025-01-09',end='2025-01-09')
        self.hire(key='H3',start='2025-01-16',end='2025-01-16')
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM HireAgreement').fetchone(),(3,))

    def test_different_vehicle_can_overlap(self):  # BUS-16
        self.hire(start='2025-01-10',end='2025-01-15',vehicle='V2')
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM HireAgreement').fetchone(),(2,))

    def test_start_and_end_updates(self):  # BUS-11,12
        self.hire()
        for key,column,value in [('H2','hireStartDate','2025-01-15'),('H1','hireEndDate','2025-01-16')]:
            with self.subTest(column=column), self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
                self.conn.execute(f'UPDATE HireAgreement SET {column}=? WHERE hireNumber=?',(value,key))

    def test_vehicle_reassignment(self):  # BUS-13,22
        self.hire(start='2025-01-10',end='2025-01-15',vehicle='V2')
        with self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
            self.conn.execute("UPDATE HireAgreement SET registrationNumber='V1' WHERE hireNumber='H2'")
        self.conn.execute("UPDATE HireAgreement SET clientNumber='C2' WHERE hireNumber='H2'")
        self.assertEqual(self.conn.execute("SELECT clientNumber FROM HireAgreement WHERE hireNumber='H2'").fetchone(),('C2',))
        self.conn.execute("UPDATE HireAgreement SET hireStartDate='2025-02-01',hireEndDate='2025-02-02',registrationNumber='V1' WHERE hireNumber='H2'")

    def test_return_mileage_does_not_affect_overlap(self):  # BUS-17
        self.conn.execute('UPDATE HireAgreement SET mileageAfterHire=NULL')
        with self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
            self.hire(start='2025-01-10',end='2025-01-12',mileageAfterHire=None)
        self.hire(start='2099-01-01',end='2099-01-05',mileageAfterHire=None)
        with self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
            self.hire(key='H3',start='2099-01-02',end='2099-01-03')

    def test_self_exclusion_and_key_change(self):  # BUS-18,19
        self.conn.execute('UPDATE HireAgreement SET hireStartDate=hireStartDate')
        self.conn.execute("UPDATE HireAgreement SET hireNumber='H9',hireEndDate='2025-01-14'")
        self.hire()
        with self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
            self.conn.execute("UPDATE HireAgreement SET hireNumber='H8',hireEndDate='2025-01-16' WHERE hireNumber='H9'")
        self.assertEqual(self.conn.execute("SELECT hireNumber FROM HireAgreement ORDER BY hireNumber").fetchall(),[('H2',),('H9',)])

    def test_vehicle_cascade_with_recursive_triggers_on_and_off(self):  # BUS-20,30
        self.hire()
        for mode in (0,1):
            with self.subTest(mode=mode), self.isolated():
                self.conn.execute(f'PRAGMA recursive_triggers={mode}')
                self.conn.execute("UPDATE Vehicle SET registrationNumber='V9' WHERE registrationNumber='V1'")
                self.assertEqual(self.conn.execute('SELECT DISTINCT registrationNumber FROM HireAgreement').fetchall(),[('V9',)])
                self.assertEqual(self.conn.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_deletion_and_replacement_allowed(self):  # BUS-21,29
        self.hire()
        self.conn.execute("INSERT OR REPLACE INTO HireAgreement VALUES ('H1','C2','V1','2025-01-10','2025-01-15',10,20)")
        with self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
            self.conn.execute("INSERT OR REPLACE INTO HireAgreement VALUES ('H1','C1','V1','2025-01-10','2025-01-16',10,20)")
        self.assertEqual(self.conn.execute("SELECT clientNumber,hireEndDate FROM HireAgreement WHERE hireNumber='H1'").fetchone(),('C2','2025-01-15'))
        self.conn.execute("DELETE FROM HireAgreement WHERE hireNumber='H1'")
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM HireAgreement').fetchone(),(1,))

    def test_row_level_and_statement_rollback(self):  # BUS-23,24,25
        self.hire()
        self.conn.execute('BEGIN')
        try:
            self.conn.execute("UPDATE Client SET firstName='Prior'")
            with self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
                self.conn.execute("UPDATE HireAgreement SET hireStartDate=CASE WHEN hireNumber='H1' THEN '2025-01-16' ELSE '2025-01-10' END, hireEndDate=CASE WHEN hireNumber='H1' THEN '2025-01-20' ELSE '2025-01-15' END")
            self.assertEqual(self.conn.execute('SELECT hireStartDate FROM HireAgreement ORDER BY hireNumber').fetchall(),[('2025-01-10',),('2025-01-16',)])
            self.assertTrue(self.conn.in_transaction)
            self.assertEqual(self.conn.execute("SELECT firstName FROM Client WHERE clientNumber='C1'").fetchone(),('Prior',))
        finally:
            self.conn.execute('ROLLBACK')

    def test_conflict_clauses_and_ignored_rows(self):  # BUS-26,27
        for clause in ('IGNORE','FAIL','ROLLBACK','REPLACE'):
            with self.subTest(clause=clause), self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
                self.conn.execute(f"INSERT OR {clause} INTO HireAgreement VALUES ('H2','C1','V1','2025-01-10','2025-01-15',10,20)")
        self.conn.execute("INSERT OR IGNORE INTO HireAgreement VALUES ('H1','C1','V1','2025-01-10','2025-01-15',10,20)")
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM HireAgreement').fetchone(),(1,))

    def test_multirow_insert_aborts_preceding_valid_row(self):
        self.conn.execute('BEGIN')
        try:
            self.conn.execute("UPDATE Client SET firstName='Prior'")
            with self.assertRaisesRegex(sqlite3.IntegrityError,'cannot overlap'):
                self.conn.execute("""INSERT INTO HireAgreement VALUES
                    ('H2','C1','V1','2025-02-01','2025-02-03',10,NULL),
                    ('H3','C1','V1','2025-01-12','2025-01-13',10,NULL)""")
            self.assertEqual(self.conn.execute('SELECT hireNumber FROM HireAgreement').fetchall(),[('H1',)])
            self.assertTrue(self.conn.in_transaction)
            self.assertEqual(self.conn.execute("SELECT firstName FROM Client WHERE clientNumber='C1'").fetchone(),('Prior',))
        finally:
            self.conn.execute('ROLLBACK')
