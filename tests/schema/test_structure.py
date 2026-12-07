from tests.base import DatabaseTestCase, ROWS, KEYS, OPTIONAL

class StructureTests(DatabaseTestCase):
    def test_tables_and_columns(self):  # STR-01, STR-02, STR-06, STR-07
        actual = self.conn.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall()
        self.assertEqual({name for name, in actual}, set(ROWS))
        for table, row in ROWS.items():
            with self.subTest(table=table):
                columns = self.conn.execute('SELECT * FROM pragma_table_info(?)', (table,)).fetchall()
                self.assertEqual([c[1] for c in columns], list(row))
                self.assertEqual([c[1] for c in columns if c[5]], [KEYS[table]])
                self.assertEqual({c[1] for c in columns if not c[3]}, set(OPTIONAL[table]))
                for c in columns:
                    value = row[c[1]]
                    expected = {str:'TEXT', int:'INTEGER', float:'REAL'}[type(value)]
                    self.assertEqual(c[2], expected)

    def test_strict_tables(self):  # STR-11
        actual = self.conn.execute('SELECT name, strict FROM pragma_table_list').fetchall()
        self.assertEqual({name: strict for name, strict in actual if name in ROWS}, dict.fromkeys(ROWS, 1))

    def test_triggers(self):  # STR-12
        rows = self.conn.execute("SELECT name, tbl_name FROM sqlite_schema WHERE type='trigger'").fetchall()
        self.assertEqual(dict(rows), {**{f'trg_{t.lower()}_dob_{op}':t for t in ('Client','Staff') for op in ('insert','update')}, **{f'trg_hire_overlap_{op}':'HireAgreement' for op in ('insert','update')}})

    def test_implicit_indexes_only(self):  # SCP-15
        rows = self.conn.execute("SELECT name, sql FROM sqlite_schema WHERE type='index'").fetchall()
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(sql is None for _, sql in rows))
