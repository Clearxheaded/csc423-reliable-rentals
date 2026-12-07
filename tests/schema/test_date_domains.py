from tests.base import SeededTestCase

DATES = [('Client','dateOfBirth'),('Staff','dateOfBirth'),('Staff','dateJoined'),('HireAgreement','hireStartDate'),('HireAgreement','hireEndDate')]

class DateDomainTests(SeededTestCase):
    def test_invalid_calendar_dates(self):  # DOM-26,27,29,30,31
        for table,column in DATES:
            for value in ('','now','2025-2-01','2025-02-1','2025/02/01','2025-02-01T00:00:00','2025-02-29','1900-02-29','2025-04-31','2025-00-01','2025-01-00','0000-01-01','10000-01-01','2025-01-01\x00'):
                self.assert_invalid(table,column,value,expected=f"chk_{table.lower()}_{column.lower()}_calendar")

    def test_valid_leap_and_boundary_dates(self):  # DOM-28,30
        for table,column in DATES:
            with self.subTest(table=table,column=column), self.isolated():
                if table=='HireAgreement':
                    # Use a same-day interval so date ordering cannot mask validation.
                    for value in ('0001-01-01','2000-02-29','9999-12-31'):
                        self.conn.execute('UPDATE HireAgreement SET hireStartDate=?,hireEndDate=?',(value,value))
                        self.assertEqual(self.conn.execute(f'SELECT {column} FROM HireAgreement').fetchone(),(value,))
                else:
                    for value in ('0001-01-01','2000-02-29'):
                        self.assert_valid_update(table,column,value)
                    if column=='dateJoined':
                        self.assert_valid_update(table,column,'9999-12-31')
