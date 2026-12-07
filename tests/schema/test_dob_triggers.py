import sqlite3
from datetime import timedelta, date
from tests.base import SeededTestCase

class DateOfBirthTriggerTests(SeededTestCase):
    def test_insert_and_update_today_or_future(self):  # BUS-05--08
        today = date.fromisoformat(self.conn.execute("SELECT date('now')").fetchone()[0])
        for table in ('Client','Staff'):
            for value in (today.isoformat(),(today+timedelta(days=1)).isoformat()):
                self.assert_invalid(table,'dateOfBirth',value,expected=f'{table} date of birth must precede')
            self.assert_valid_update(table,'dateOfBirth',(today-timedelta(days=1)).isoformat())
            self.assert_valid_update(table,'dateOfBirth',None)  # BUS-09

    def test_abort_preserves_prior_statement_and_reverses_all_rows(self):  # BUS-23,24
        self.insert('Client',clientNumber='C2',drivingLicenseNumber='L2')
        self.conn.execute('BEGIN')
        try:
            self.conn.execute("UPDATE Client SET firstName='Prior'")
            with self.assertRaisesRegex(sqlite3.IntegrityError,'Client date of birth'):
                self.conn.execute("UPDATE Client SET dateOfBirth=CASE WHEN clientNumber='C1' THEN '1980-01-01' ELSE date('now') END")
            self.assertTrue(self.conn.in_transaction)
            self.assertEqual(self.conn.execute('SELECT firstName,dateOfBirth FROM Client ORDER BY clientNumber').fetchall(), [('Prior','1990-01-01')]*2)
        finally:
            self.conn.execute('ROLLBACK')

    def test_conflict_clauses_do_not_override_trigger_abort(self):  # BUS-26
        for clause in ('IGNORE','FAIL','ROLLBACK','REPLACE'):
            with self.subTest(clause=clause), self.assertRaisesRegex(sqlite3.IntegrityError,'Staff date of birth'):
                self.conn.execute(f"UPDATE OR {clause} Staff SET dateOfBirth=date('now')")

    def test_ignored_insert_does_not_fire_after_trigger(self):  # BUS-27
        self.conn.execute("INSERT OR IGNORE INTO Client(clientNumber,firstName,lastName,drivingLicenseNumber,dateOfBirth) VALUES ('C1','A','B','L2',date('now'))")
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM Client').fetchone(),(1,))
