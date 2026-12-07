from tests.base import SeededTestCase

class NumericDomainTests(SeededTestCase):
    def test_positive_values(self):  # DOM-01,03,04
        for column in ('dailyHireRate','engineSize','capacity'):
            for value in (0,-1):
                self.assert_invalid('Vehicle',column,value,expected=f'chk_vehicle_{column.lower()}_positive')
            self.assert_valid_update('Vehicle',column,1)

    def test_nonnegative_values(self):  # DOM-02,05,06,07
        for table,column in [('Vehicle','currentMileage'),('HireAgreement','mileageBeforeHire'),('HireAgreement','mileageAfterHire'),('Staff','salary')]:
            constraint = 'chk_hireagreement_mileage_order' if column=='mileageAfterHire' else f'chk_{table.lower()}_{column.lower()}_nonnegative'
            self.assert_invalid(table,column,-1,expected=constraint)
            if column=='mileageAfterHire':
                with self.isolated():
                    self.update(table,'mileageBeforeHire',0)
                    self.assert_valid_update(table,column,0)
            else:
                self.assert_valid_update(table,column,0)

    def test_finite_real_values(self):  # DOM-09
        for table,column in [('Vehicle','engineSize'),('Vehicle','dailyHireRate'),('Staff','salary')]:
            self.assert_invalid(table,column,float('inf'),expected=f'chk_{table.lower()}_{column.lower()}_finite')
            self.assert_invalid(table,column,float('-inf'),expected=f'chk_{table.lower()}_{column.lower()}_'+('nonnegative' if table=='Staff' else 'positive'))
            self.assert_valid_update(table,column,1.7976931348623157e308)

    def test_nan_storage_semantics(self):
        self.update('Vehicle','engineSize',float('nan'))
        self.assertEqual(self.conn.execute('SELECT engineSize FROM Vehicle').fetchone(),(None,))
        self.assert_invalid('Vehicle','dailyHireRate',float('nan'))
