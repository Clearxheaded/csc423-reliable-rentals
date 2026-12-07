import sqlite3
from tests.base import SeededTestCase

class InterattributeTests(SeededTestCase):
    def test_date_order(self):  # BUS-01
        self.assert_invalid('HireAgreement','hireEndDate','2025-01-09',expected='chk_hireagreement_date_order')
        # Explicit insert with fresh nonoverlapping identifier and inverted dates.
        with self.assertRaisesRegex(sqlite3.IntegrityError,'chk_hireagreement_date_order'):
            self.insert('HireAgreement',hireNumber='H2',hireStartDate='2025-03-02',hireEndDate='2025-03-01')
        self.assert_valid_update('HireAgreement','hireEndDate','2025-01-10')

    def test_mileage_order(self):  # BUS-02,03
        self.assert_invalid('HireAgreement','mileageAfterHire',9,expected='chk_hireagreement_mileage_order')
        self.assert_invalid('HireAgreement','mileageBeforeHire',21,expected='chk_hireagreement_mileage_order')
        self.assert_valid_update('HireAgreement','mileageAfterHire',10)
        self.assert_valid_update('HireAgreement','mileageAfterHire',None)
