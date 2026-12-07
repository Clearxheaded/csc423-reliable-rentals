import io
import os
import sqlite3
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tests.base import SeededTestCase
from src import database, create_schema as schema, inspection

class DatabaseManagementTests(SeededTestCase):
    def test_connection_configuration(self):  # MGT-01,02
        for mode in ('ro','rw','rwc'):
            with closing(database.get_connection(self.db_path,mode=mode)) as conn:
                self.assertEqual(conn.execute('PRAGMA foreign_keys').fetchone(),(1,))
                self.assertFalse(conn.in_transaction)
        with self.assertRaises(ValueError):
            database.get_connection(self.db_path,mode='invalid')

    def test_create_repeat_preserves_data(self):  # MGT-03,04
        before=self.conn.execute('SELECT * FROM sqlite_schema ORDER BY name').fetchall()
        schema.create_schema(self.db_path)
        self.assertEqual(self.conn.execute('SELECT * FROM sqlite_schema ORDER BY name').fetchall(),before)
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM HireAgreement').fetchone(),(1,))

    def test_creation_rollback(self):  # MGT-05
        path=self.db_path.parent/'new.db'
        sql_dir=self.db_path.parent/'bad_sql'
        sql_dir.mkdir()
        (sql_dir/'schema.sql').write_text((schema.SQL_DIR/'schema.sql').read_text())
        (sql_dir/'triggers.sql').write_text('INVALID SQL;')
        with patch.object(schema,'SQL_DIR',sql_dir), self.assertRaises(sqlite3.OperationalError):
            schema.create_schema(path)
        with closing(database.get_connection(path)) as conn:
            self.assertEqual(conn.execute('SELECT name FROM sqlite_schema').fetchall(),[])

    def test_drop_repeat_and_file_preservation(self):  # MGT-06--08,10
        self.conn.execute('CREATE TABLE Unrelated (value TEXT)')
        self.conn.execute("INSERT INTO Unrelated VALUES ('keep')")
        for _ in range(2):
            schema.drop_schema(self.db_path)
            self.assertTrue(self.db_path.is_file())
            self.assertEqual(self.conn.execute('SELECT name FROM sqlite_schema').fetchall(),[('Unrelated',)])
            self.assertEqual(self.conn.execute('SELECT * FROM Unrelated').fetchall(),[('keep',)])

    def test_drop_rollback(self):  # MGT-09
        sql_dir=self.db_path.parent/'bad_drop'
        sql_dir.mkdir()
        (sql_dir/'drop_schema.sql').write_text('DROP TABLE HireAgreement; INVALID SQL;')
        with patch.object(schema,'SQL_DIR',sql_dir), self.assertRaises(sqlite3.OperationalError):
            schema.drop_schema(self.db_path)
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM HireAgreement').fetchone(),(1,))

    def test_active_transaction_is_not_committed(self):  # MGT-11
        self.conn.execute('BEGIN')
        try:
            self.conn.execute("UPDATE Outlet SET address='uncommitted'")
            with self.assertRaises(RuntimeError):
                database.execute_script_transaction(self.conn,'CREATE TABLE Other(x);')
            self.assertTrue(self.conn.in_transaction)
            with closing(database.get_connection(self.db_path,mode='ro')) as observer:
                self.assertEqual(observer.execute('SELECT address FROM Outlet').fetchone(),('Test outlet',))
        finally:
            self.conn.execute('ROLLBACK')

    def test_transaction_rollback_and_borrowed_connection(self):  # MGT-12,15
        with self.assertRaises(sqlite3.OperationalError):
            database.execute_script_transaction(self.conn,"UPDATE Outlet SET address='bad'; INVALID SQL;")
        self.assertFalse(self.conn.in_transaction)
        self.assertEqual(self.conn.execute('SELECT address FROM Outlet').fetchone(),('Test outlet',))
        database.execute_script_transaction(self.conn,"UPDATE Outlet SET address='good';")
        self.assertEqual(self.conn.execute('SELECT address FROM Outlet').fetchone(),('good',))

    def test_owned_connection_closed_on_success_and_failure(self):  # MGT-13,14
        for fails in (False,True):
            conn=database.get_connection(self.db_path)
            self.addCleanup(conn.close)
            with patch.object(schema,'get_connection',return_value=conn):
                if fails:
                    with patch.object(schema,'execute_script_transaction',side_effect=sqlite3.OperationalError('test')), self.assertRaises(sqlite3.OperationalError):
                        schema.create_schema(self.db_path)
                else:
                    schema.create_schema(self.db_path)
            with self.assertRaises(sqlite3.ProgrammingError):
                conn.execute('SELECT 1')

    def test_read_only(self):  # MGT-16
        with closing(database.get_connection(self.db_path,mode='ro')) as conn:
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute('DELETE FROM HireAgreement')

    def test_missing_file_and_directory(self):  # MGT-17--19
        missing=self.db_path.parent/'missing.db'
        for mode in ('rw','ro'):
            with self.assertRaises(sqlite3.OperationalError):
                database.get_connection(missing,mode=mode)
            self.assertFalse(missing.exists())
        with self.assertRaises(sqlite3.OperationalError):
            schema.drop_schema(missing)
        self.assertFalse(missing.exists())
        schema.create_schema(missing)
        self.assertTrue(missing.is_file())
        path=self.db_path.parent/'absent'/'db.db'
        with self.assertRaises(sqlite3.OperationalError):
            schema.create_schema(path)
        self.assertFalse(path.parent.exists())

    def test_project_relative_paths(self):  # MGT-20,21
        previous=Path.cwd()
        try:
            os.chdir(self.db_path.parent)
            self.assertEqual(database.DB_PATH,database.PROJECT_ROOT/'reliable_rentals.db')
            self.assertTrue(database.DB_PATH.is_absolute())
            schema.create_schema('alternate.db')
            self.assertTrue(Path('alternate.db').is_file())
        finally:
            os.chdir(previous)

    def test_uri_sensitive_paths(self):  # MGT-22
        path=self.db_path.parent/'a #?% café.db'
        schema.create_schema(path)
        with closing(database.get_connection(path,mode='ro')) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM Outlet').fetchone(),(0,))
        self.assertTrue(path.is_file())

    def test_inspection_read_only(self):  # MGT-23
        before=list(self.conn.iterdump())
        with redirect_stdout(io.StringIO()) as output:
            inspection.display_schema(self.db_path)
            inspection.display_table_contents(self.db_path)
            inspection.display_tuple_counts(self.db_path)
        self.assertIn('Tables: 5',output.getvalue())
        self.assertIn('Total tuples: 5',output.getvalue())
        self.assertEqual(list(self.conn.iterdump()),before)

    def test_failed_foreign_key_verification_closes_connection(self):
        from unittest.mock import Mock
        conn=Mock()
        conn.execute.return_value.fetchone.return_value=(0,)
        with patch.object(database.sqlite3,'connect',return_value=conn), self.assertRaisesRegex(RuntimeError,'Foreign key enforcement'):
            database.get_connection(self.db_path)
        self.assertEqual([c.args[0] for c in conn.execute.call_args_list],['PRAGMA foreign_keys = ON;','PRAGMA foreign_keys;'])
        conn.close.assert_called_once_with()

    def test_operations_do_not_create_missing_files(self):
        from src import populate_database, queries
        missing=self.db_path.parent/'missing.db'
        operations=[lambda: populate_database.populate_database(missing),lambda: queries.daily_rental_rate('V1',missing),lambda: inspection.display_schema(missing),lambda: inspection.display_table_contents(missing),lambda: inspection.display_tuple_counts(missing)]
        for operation in operations:
            with self.subTest(operation=operation), self.assertRaises(sqlite3.OperationalError):
                operation()
            self.assertFalse(missing.exists())

    def test_connection_ownership_across_modules(self):
        from src import populate_database, queries
        operations=[(schema,lambda: schema.drop_schema(self.db_path)),(populate_database,lambda: populate_database.populate_database(self.db_path)),(queries,lambda: queries.daily_rental_rate('V1',self.db_path)),(inspection,lambda: inspection.display_schema(self.db_path)),(inspection,lambda: inspection.display_table_contents(self.db_path)),(inspection,lambda: inspection.display_tuple_counts(self.db_path))]
        for module, operation in operations:
            for fail in (False,True):
                with self.subTest(module=module.__name__,operation=operation,fail=fail):
                    # A fresh file for each scenario, then inject an owned connection.
                    schema.drop_schema(self.db_path)
                    schema.create_schema(self.db_path)
                    conn=database.get_connection(self.db_path,mode='ro' if fail and module in (schema,populate_database) else 'rw')
                    self.addCleanup(conn.close)
                    if fail and module in (queries,inspection):
                        conn.execute('DROP TABLE HireAgreement')
                        conn.execute('DROP TABLE Vehicle')
                        conn.execute('DROP TABLE Staff')
                        conn.execute('DROP TABLE Client')
                        conn.execute('DROP TABLE Outlet')
                        # display_schema tolerates absent tables, so force the first SQL call to fail.
                        if operation is operations[3][1]:
                            conn.set_authorizer(lambda *args: sqlite3.SQLITE_DENY)
                    with patch.object(module,'get_connection',return_value=conn), redirect_stdout(io.StringIO()):
                        if fail:
                            with self.assertRaises(sqlite3.DatabaseError):
                                operation()
                        else:
                            operation()
                    with self.assertRaises(sqlite3.ProgrammingError):
                        conn.execute('SELECT 1')

    def test_operational_connection_modes(self):
        """Verify the mode requested by each public database operation."""
        from src import populate_database, queries
        # Use a separate empty database for the population and deletion calls.
        path = self.db_path.parent / 'modes.db'
        operations = [
            (schema, 'rwc', lambda: schema.create_schema(path)),
            (populate_database, 'rw', lambda: populate_database.populate_database(path)),
            (queries, 'ro', lambda: queries.vehicles_at_outlet('O001', path)),
            (queries, 'ro', lambda: queries.client_hire_agreements('C001', path)),
            (queries, 'ro', lambda: queries.staff_at_outlet('O001', path)),
            (queries, 'ro', lambda: queries.vehicle_hire_agreements('V001', path)),
            (queries, 'ro', lambda: queries.daily_rental_rate('V001', path)),
            (inspection, 'ro', lambda: inspection.display_schema(path)),
            (inspection, 'ro', lambda: inspection.display_schema(path, compact=True)),
            (inspection, 'ro', lambda: inspection.display_table_contents(path)),
            (inspection, 'ro', lambda: inspection.display_table_contents(path, table='Outlet')),
            (inspection, 'ro', lambda: inspection.display_table_contents(path, compact=True)),
            (inspection, 'ro', lambda: inspection.display_tuple_counts(path)),
            (schema, 'rw', lambda: schema.drop_schema(path)),
        ]
        for module, mode, operation in operations:
            with self.subTest(module=module.__name__, mode=mode, operation=operation):
                with patch.object(module, 'get_connection', wraps=database.get_connection) as connect, redirect_stdout(io.StringIO()):
                    operation()
                connect.assert_called_once_with(path, mode=mode)
