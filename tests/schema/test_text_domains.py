from tests.base import SeededTestCase, IDENTIFIERS

DESCRIPTIVE = {'Outlet':('address',), 'Client':('firstName','lastName','homeAddress'), 'Vehicle':('make','model'), 'Staff':('firstName','lastName','homeAddress','jobTitle')}
PHONES = {'Outlet':('phoneNumber','faxNumber'), 'Client':('phoneNumber',), 'Staff':('homePhoneNumber',)}

class TextDomainTests(SeededTestCase):
    def test_identifier_rejections(self):  # DOM-10--16, DOM-21
        for table, columns in IDENTIFIERS.items():
            for column in columns:
                for value in ('','lower','A B','A\tB','Aé','A\x7f','A\x00B','_AB','AB_','A__B'):
                    suffix = {'':'nonempty','lower':'uppercase','A\x00B':'no_nul','_AB':'underscores','AB_':'underscores','A__B':'underscores'}.get(value, 'printable_ascii')
                    self.assert_invalid(table,column,value,expected=f'chk_{table.lower()}_{column.lower()}_{suffix}')

    def test_identifier_format_and_comparison(self):  # DOM-13,17,18
        self.insert('Outlet',outletNumber='A_B!9')
        self.insert('Outlet',outletNumber='AB!9')
        self.assertEqual(self.conn.execute("SELECT outletNumber FROM Outlet WHERE outletNumber='a_b!9'").fetchone(), ('A_B!9',))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM Outlet WHERE outletNumber IN ('A_B!9','AB!9')").fetchone(),(2,))
        self.conn.execute("UPDATE Outlet SET address='Updated' WHERE outletNumber='a_b!9'")
        self.assertEqual(self.conn.execute("SELECT address FROM Outlet WHERE outletNumber='A_B!9'").fetchone(),('Updated',))
        self.conn.execute("DELETE FROM Outlet WHERE outletNumber='a_b!9'")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM Outlet WHERE outletNumber='A_B!9'").fetchone(),(0,))

    def test_descriptive_text(self):  # DOM-19--23
        for table, columns in DESCRIPTIVE.items():
            for column in columns:
                for value in ('', ' ', '\t', '\n', '\r', '\v', '\f', ' \t\n\r\v\f', 'A\x00B'):
                    suffix = 'no_nul' if '\x00' in value else 'nonblank'
                    self.assert_invalid(table,column,value,expected=f'chk_{table.lower()}_{column.lower()}_{suffix}')
                self.assert_valid_update(table,column,'  Álvarez 東京 \t')

    def test_sex_codes(self):  # DOM-24
        for value in ('M','F','O'):
            self.assert_valid_update('Staff','sex',value)
        for value in ('m','X','MF','M\x00',' M',''):
            self.assert_invalid('Staff','sex',value,expected='chk_staff_sex_code')

    def test_phone_and_fax_syntax(self):  # DOM-25
        for table,columns in PHONES.items():
            for column in columns:
                for value in ('','+','+0','123','+12 34','+1-2','+1a','+1\x00','+1234567890123456','+１２'):
                    suffix = 'no_nul' if '\x00' in value else 'format'
                    self.assert_invalid(table,column,value,expected=f'chk_{table.lower()}_{column.lower()}_{suffix}')
                for value in ('+1','+123456789012345'):
                    self.assert_valid_update(table,column,value)

    def test_all_identifier_columns_accept_and_compare_valid_values(self):
        # A parent-key change cascades to every corresponding FK. Check the
        # column's own collation, not just the parent comparison in a join.
        for table, columns in IDENTIFIERS.items():
            for column in columns:
                with self.subTest(table=table,column=column), self.isolated():
                    parents = {('Vehicle','outletNumber'):'Outlet', ('Staff','outletNumber'):'Outlet', ('HireAgreement','clientNumber'):'Client', ('HireAgreement','registrationNumber'):'Vehicle'}
                    parent = parents.get((table,column),table)
                    self.update(parent,column,'A_B!9')
                    self.assertEqual(self.conn.execute(f'SELECT {column} FROM {table} WHERE {column}=?',('a_b!9',)).fetchone(),('A_B!9',))
                    self.assertEqual(self.conn.execute(f'SELECT {column} FROM {table} WHERE {column}=?',('AB!9',)).fetchall(),[])
                    if parent != table:
                        self.update(table,column,'A_B!9')
