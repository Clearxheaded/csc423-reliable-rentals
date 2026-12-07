from datetime import date, timedelta

from tests.base import DatabaseTestCase
from src import queries
from src.populate_database import populate_database

class QueryTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        populate_database(self.db_path)

    def test_vehicles_at_outlet(self):
        columns,rows=queries.vehicles_at_outlet('O001',self.db_path)
        self.assertEqual(columns,('outletNumber','registrationNumber','make','model'))
        self.assertEqual(rows,[('O001','V001','Toyota','Corolla'),('O001','V002','Honda','Civic')])
        self.assertEqual(queries.vehicles_at_outlet('O005',self.db_path)[1],[])

    def test_client_hire_agreements(self):  # UIDD §12: excludes future; does not require return mileage
        columns,rows=queries.client_hire_agreements('C001',self.db_path)
        self.assertEqual(columns,('hireNumber','clientNumber','registrationNumber','make','model','hireStartDate','hireEndDate','mileageBeforeHire','mileageAfterHire'))
        self.assertEqual(rows,[('H001','C001','V001','Toyota','Corolla','2025-01-10','2025-01-13',31000,31300),('H003','C001','V002','Honda','Civic','2025-02-01','2025-02-05',20000,20400)])
        self.assertEqual(queries.client_hire_agreements('C005',self.db_path)[1],[])

    def test_staff_at_outlet(self):
        columns,rows=queries.staff_at_outlet('O001',self.db_path)
        self.assertEqual(columns,('outletNumber','staffNumber','firstName','lastName','jobTitle'))
        self.assertEqual(rows,[('O001','S001','Eva','Cruz','Manager'),('O001','S002','Ian','Cole','Agent')])
        self.assertEqual(queries.staff_at_outlet('O005',self.db_path)[1],[])

    def test_vehicle_hire_agreements(self):
        columns,rows=queries.vehicle_hire_agreements('V001',self.db_path)
        self.assertEqual(columns,('hireNumber','registrationNumber','clientNumber','firstName','lastName','hireStartDate','hireEndDate','mileageBeforeHire','mileageAfterHire'))
        self.assertEqual(rows,[('H001','V001','C001','Ana','Diaz','2025-01-10','2025-01-13',31000,31300),('H002','V001','C002','Leo','Park','2025-01-14','2025-01-17',31300,31750)])
        self.assertEqual(queries.vehicle_hire_agreements('V005',self.db_path)[1],[])

    def test_daily_rental_rate(self):
        columns,rows=queries.daily_rental_rate('V001',self.db_path)
        self.assertEqual(columns,('registrationNumber','make','model','dailyHireRate'))
        self.assertEqual(rows,[('V001','Toyota','Corolla',45.0)])

    def test_parameters_and_case_insensitive_lookup(self):
        for function,parameter in [(queries.vehicles_at_outlet,'O001'),(queries.client_hire_agreements,'C001'),(queries.staff_at_outlet,'O001'),(queries.vehicle_hire_agreements,'V001'),(queries.daily_rental_rate,'V001')]:
            with self.subTest(function=function.__name__):
                expected=function(parameter,self.db_path)
                self.assertEqual(function(parameter.lower(),self.db_path),expected)
                for value in ('MISSING',"' OR 1=1 --"):
                    self.assertEqual(function(value,self.db_path),(expected[0],[]))

    def test_all_existing_outlets_vehicle_results(self):
        expected = {
            'O001': [('O001','V001','Toyota','Corolla'), ('O001','V002','Honda','Civic')],
            'O002': [('O002','V003','Ford','Escape')],
            'O003': [('O003','V004','Mazda','CX-5')],
            'O004': [('O004','V005','Kia','Soul')],
            'O005': [],
        }
        self.assert_all_parameters(queries.vehicles_at_outlet, expected)

    def test_all_existing_clients_agreement_results(self):
        expected = {
            'C001': [('H001','C001','V001','Toyota','Corolla','2025-01-10','2025-01-13',31000,31300), ('H003','C001','V002','Honda','Civic','2025-02-01','2025-02-05',20000,20400)],
            'C002': [('H002','C002','V001','Toyota','Corolla','2025-01-14','2025-01-17',31300,31750)],
            'C003': [('H004','C003','V003','Ford','Escape','2025-02-01','2025-02-02',27000,27100)],
            'C004': [('H005','C004','V004','Mazda','CX-5','2025-03-01','2025-03-01',18000,None)],
            'C005': [],
        }
        self.assert_all_parameters(queries.client_hire_agreements, expected)

    def test_all_existing_outlets_staff_results(self):
        expected = {
            'O001': [('O001','S001','Eva','Cruz','Manager'), ('O001','S002','Ian','Cole','Agent')],
            'O002': [('O002','S003','Ari','Kim','Agent')],
            'O003': [('O003','S004','Noa','Gray','Manager')],
            'O004': [('O004','S005','Max','Fox','Technician')],
            'O005': [],
        }
        self.assert_all_parameters(queries.staff_at_outlet, expected)

    def test_all_existing_vehicles_agreement_results(self):
        expected = {
            'V001': [('H001','V001','C001','Ana','Diaz','2025-01-10','2025-01-13',31000,31300), ('H002','V001','C002','Leo','Park','2025-01-14','2025-01-17',31300,31750)],
            'V002': [('H003','V002','C001','Ana','Diaz','2025-02-01','2025-02-05',20000,20400)],
            'V003': [('H004','V003','C003','Mia','Reed','2025-02-01','2025-02-02',27000,27100)],
            'V004': [('H005','V004','C004','Omar','Ali','2025-03-01','2025-03-01',18000,None)],
            'V005': [],
        }
        self.assert_all_parameters(queries.vehicle_hire_agreements, expected)

    def test_all_existing_vehicles_rate_results(self):
        expected = {
            'V001': [('V001','Toyota','Corolla',45.0)],
            'V002': [('V002','Honda','Civic',50.0)],
            'V003': [('V003','Ford','Escape',65.0)],
            'V004': [('V004','Mazda','CX-5',70.0)],
            'V005': [('V005','Kia','Soul',42.0)],
        }
        self.assert_all_parameters(queries.daily_rental_rate, expected)

    def assert_all_parameters(self, function, expected):
        # Independent, explicit expected tuples; do not derive the oracle from
        # the query under test. Exercise every seeded identifier in both cases.
        for identifier, rows in expected.items():
            for parameter in (identifier, identifier.lower()):
                with self.subTest(query=function.__name__, parameter=parameter):
                    self.assertEqual(function(parameter, self.db_path)[1], rows)

    def test_rental_history_date_boundary_and_return_mileage(self):
        # V005/C005 have no seeded agreements. Replace a single test record
        # between scenarios so overlap constraints cannot mask query behavior.
        today = date.fromisoformat(self.conn.execute("SELECT date('now')").fetchone()[0])
        yesterday = (today - timedelta(days=1)).isoformat()
        earlier = (today - timedelta(days=3)).isoformat()
        tomorrow = (today + timedelta(days=1)).isoformat()
        later = (today + timedelta(days=3)).isoformat()
        today = today.isoformat()
        cases = (
            ('past completed', earlier, yesterday, 15100, True),
            ('past missing return', earlier, yesterday, None, True),
            ('ongoing scheduled', yesterday, tomorrow, None, True),
            ('starts today', today, today, None, False),
            ('starts today with return mileage', today, today, 15100, False),
            ('future', tomorrow, later, None, False),
            ('future with return mileage', tomorrow, later, 15100, False),
        )
        for name, start, end, returned, included in cases:
            with self.subTest(case=name):
                self.conn.execute("DELETE FROM HireAgreement WHERE hireNumber = 'H007'")
                self.insert('HireAgreement', hireNumber='H007', clientNumber='C005',
                            registrationNumber='V005', hireStartDate=start, hireEndDate=end,
                            mileageBeforeHire=15000, mileageAfterHire=returned)
                client_expected = [('H007','C005','V005','Kia','Soul',start,end,15000,returned)] if included else []
                vehicle_expected = [('H007','V005','C005','Sam','Lee',start,end,15000,returned)] if included else []
                self.assertEqual(queries.client_hire_agreements('C005', self.db_path)[1], client_expected)
                self.assertEqual(queries.vehicle_hire_agreements('V005', self.db_path)[1], vehicle_expected)
                # A UTC midnight rollover would invalidate the test's boundary.
                self.assertEqual(self.conn.execute("SELECT date('now')").fetchone()[0], today)
