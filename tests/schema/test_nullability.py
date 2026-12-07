from tests.base import SeededTestCase, ROWS, OPTIONAL

class NullabilityTests(SeededTestCase):
    def test_mandatory_attributes(self):  # STR-06
        for table,row in ROWS.items():
            for column in row.keys() - set(OPTIONAL[table]):
                self.assert_invalid(table,column,None,expected=f"NOT NULL constraint failed: {table}.{column}")

    def test_optional_attributes(self):  # STR-07, DOM-32
        for table, columns in OPTIONAL.items():
            for column in columns:
                self.assert_valid_update(table,column,None)

    def test_optional_attributes_on_insert(self):
        from tests.base import KEYS
        for table, columns in OPTIONAL.items():
            with self.subTest(table=table), self.isolated():
                changes={column:None for column in columns}
                changes[KEYS[table]]='NEW1'
                if table=='Client':
                    changes['drivingLicenseNumber']='L2'
                if table=='HireAgreement':
                    changes.update(hireStartDate='2025-02-01',hireEndDate='2025-02-02')
                self.insert(table,**changes)
                row=self.conn.execute(f"SELECT {','.join(columns)} FROM {table} WHERE {KEYS[table]}='NEW1'").fetchone()
                self.assertEqual(row,(None,)*len(columns))
