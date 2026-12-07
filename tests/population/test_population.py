import sqlite3
from unittest.mock import patch
from tests.base import DatabaseTestCase, ROWS
from src import populate_database as population

class PopulationTests(DatabaseTestCase):
    def test_counts_and_integrity(self):  # P3-02
        population.populate_database(self.db_path)
        expected={'Outlet':5,'Client':5,'Vehicle':5,'Staff':5,'HireAgreement':6}
        for table,count in expected.items():
            with self.subTest(table=table):
                self.assertEqual(self.conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone(),(count,))
                self.assertGreaterEqual(count,5)
        self.assertEqual(self.conn.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(self.conn.execute('PRAGMA integrity_check').fetchone(),('ok',))

    def test_population_is_atomic(self):
        bad=population.INSERT_BATCHES[:-1]+((population.INSERT_BATCHES[-1][0],(('BAD','MISSING','V001','2025-01-01','2025-01-02',0,None),)),)
        with patch.object(population,'INSERT_BATCHES',bad), self.assertRaises(sqlite3.IntegrityError):
            population.populate_database(self.db_path)
        for table in ROWS:
            self.assertEqual(self.conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone(),(0,))

    def test_repeated_population_is_not_destructive(self):
        population.populate_database(self.db_path)
        before=list(self.conn.iterdump())
        with self.assertRaises(sqlite3.IntegrityError):
            population.populate_database(self.db_path)
        self.assertEqual(list(self.conn.iterdump()),before)
