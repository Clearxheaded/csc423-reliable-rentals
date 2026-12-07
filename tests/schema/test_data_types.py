from tests.base import SeededTestCase, ROWS

class DataTypeTests(SeededTestCase):
    def test_storage_classes(self):  # STR-11, DOM-08
        for table, row in ROWS.items():
            for column,value in row.items():
                with self.subTest(table=table,column=column):
                    expected={str:'text',int:'integer',float:'real'}[type(value)]
                    self.assertEqual(self.conn.execute(f'SELECT typeof({column}) FROM {table}').fetchone(),(expected,))
                    self.assert_invalid(table,column,b'blob',expected='cannot store BLOB value')
                    if type(value) in (int,float):
                        self.assert_invalid(table,column,'not-a-number',expected='cannot store TEXT value')
                    if type(value) is int:
                        self.assert_invalid(table,column,1.25,expected='cannot store REAL value')

    def test_lossless_numeric_coercion(self):
        self.update('Vehicle','capacity','4.0')
        self.assertEqual(self.conn.execute('SELECT capacity, typeof(capacity) FROM Vehicle').fetchone(),(4,'integer'))
