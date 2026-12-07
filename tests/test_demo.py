"""Verify reproducible demonstration execution and screenshot evidence prompts."""
import io
from contextlib import redirect_stdout
from unittest.mock import patch
from tests.base import DatabaseTestCase
from src import demo, inspection


class DemoTests(DatabaseTestCase):
    def test_screenshot_sequence(self):
        captured=[]
        output=io.StringIO()
        def pause(prompt):
            self.assertEqual(prompt,'Press ENTER to continue...')
            captured.append(output.getvalue().split('Capture screenshot: ')[-1].strip())
        with redirect_stdout(output), patch('builtins.input',side_effect=pause):
            demo.run_demo(self.db_path,screenshots=True)
        expected=['schema/structure.png','schema/empty_relations.png','population/tuple_counts.png',
                  'population/outlet.png','population/vehicle.png','population/client.png',
                  'population/hire_agreement.png','population/staff.png']
        expected += [f'queries/query{i}.png' for i in range(1,6)]
        self.assertEqual(captured,[f'REPORTS/screenshots/{name}' for name in expected])
        self.assertIn('Total tuples: 0',output.getvalue())
        self.assertIn('Total tuples: 26',output.getvalue())
        self.assertIn('Demonstration completed successfully.',output.getvalue())
        for sql in inspection.TABLE_QUERIES.values():
            self.assertIn(sql,output.getvalue())

    def test_independent_stages_and_reset(self):
        for stage,expected in [('population',26),('queries',26),('schema',0),('all',26)]:
            with self.subTest(stage=stage), redirect_stdout(io.StringIO()):
                demo.run_demo(self.db_path,stage=stage)
                count=sum(self.conn.execute(sql).fetchone()[0] for sql in inspection.COUNT_QUERIES.values())
                self.assertEqual(count,expected)
        before=list(self.conn.iterdump())
        with redirect_stdout(io.StringIO()):
            demo.run_demo(self.db_path)
        self.assertEqual(list(self.conn.iterdump()),before)

    def test_schema_evidence_contains_actual_metadata_and_empty_headers(self):
        output = io.StringIO()
        with redirect_stdout(output), patch('builtins.input', return_value=''):
            demo.run_demo(self.db_path, stage='schema', screenshots=True)
        structure, empty = output.getvalue().split('=== Stage 1: Empty relations ===')
        for expected in ('outletNumber:T!/PK', 'drivingLicenseNumber:T!/AK',
                         'dailyHireRate:R!', 'capacity:I?', 'mileageAfterHire:I?',
                         'FK registrationNumber -> Vehicle.registrationNumber (UPDATE CASCADE, DELETE RESTRICT)',
                         'FK clientNumber -> Client.clientNumber (UPDATE CASCADE, DELETE RESTRICT)',
                         'trg_hire_overlap_insert (HireAgreement)'):
            self.assertIn(expected, structure)
        self.assertEqual(structure.count('FK outletNumber -> Outlet.outletNumber (UPDATE CASCADE, DELETE RESTRICT)'), 2)
        self.assertEqual(empty.count('(0 rows)'), 5)
        self.assertIn('Total tuples: 0', empty)
        for table, sql in inspection.TABLE_QUERIES.items():
            self.assertIn(sql, empty)
            columns = [row[1] for row in self.conn.execute('SELECT * FROM pragma_table_info(?);', (table,))]
            section = empty.split(sql, 1)[1].split('(0 rows)', 1)[0]
            self.assertEqual(' '.join(section.split()), ', '.join(columns))

    def test_rental_history_presentation(self):
        output = io.StringIO()
        with redirect_stdout(output):
            demo.run_demo(self.db_path, stage='queries')
        for number in (2, 4):
            section = output.getvalue().split(f'=== Stage 3: Query {number} — ', 1)[1].split('=== Stage 3:', 1)[0]
            self.assertIn("h.hireStartDate < date('now')", section)
            self.assertIn('actual commencement/completion not verified', section)
            self.assertIn('H001', section)
            self.assertNotIn('H006', section)
