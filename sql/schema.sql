-- Reliable Rentals: declarative constraints (UIDD and SDSM).
-- Transaction boundaries are supplied by src/database.py.

CREATE TABLE IF NOT EXISTS Outlet (
    outletNumber TEXT COLLATE NOCASE NOT NULL PRIMARY KEY
        CONSTRAINT chk_outlet_outletnumber_nonempty
        CHECK (length(outletNumber) > 0)
        CONSTRAINT chk_outlet_outletnumber_no_nul
        CHECK (instr(outletNumber, char(0)) = 0)
        CONSTRAINT chk_outlet_outletnumber_printable_ascii
        CHECK (outletNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_outlet_outletnumber_uppercase
        CHECK (outletNumber = UPPER(outletNumber) COLLATE BINARY)
        CONSTRAINT chk_outlet_outletnumber_underscores
        CHECK (outletNumber NOT GLOB '_*' AND outletNumber NOT GLOB '*_' AND outletNumber NOT GLOB '*__*'),
    address TEXT NOT NULL
        CONSTRAINT chk_outlet_address_nonblank
        CHECK (length(trim(address, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_outlet_address_no_nul
        CHECK (instr(address, char(0)) = 0),
    phoneNumber TEXT
        CONSTRAINT chk_outlet_phonenumber_no_nul
        CHECK (instr(phoneNumber, char(0)) = 0)
        CONSTRAINT chk_outlet_phonenumber_format
        CHECK (length(phoneNumber) BETWEEN 2 AND 16 AND phoneNumber GLOB '+[1-9]*' AND substr(phoneNumber, 2) NOT GLOB '*[^0-9]*'),
    faxNumber TEXT
        CONSTRAINT chk_outlet_faxnumber_no_nul
        CHECK (instr(faxNumber, char(0)) = 0)
        CONSTRAINT chk_outlet_faxnumber_format
        CHECK (length(faxNumber) BETWEEN 2 AND 16 AND faxNumber GLOB '+[1-9]*' AND substr(faxNumber, 2) NOT GLOB '*[^0-9]*')
) STRICT;

CREATE TABLE IF NOT EXISTS Client (
    clientNumber TEXT COLLATE NOCASE NOT NULL PRIMARY KEY
        CONSTRAINT chk_client_clientnumber_nonempty
        CHECK (length(clientNumber) > 0)
        CONSTRAINT chk_client_clientnumber_no_nul
        CHECK (instr(clientNumber, char(0)) = 0)
        CONSTRAINT chk_client_clientnumber_printable_ascii
        CHECK (clientNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_client_clientnumber_uppercase
        CHECK (clientNumber = UPPER(clientNumber) COLLATE BINARY)
        CONSTRAINT chk_client_clientnumber_underscores
        CHECK (clientNumber NOT GLOB '_*' AND clientNumber NOT GLOB '*_' AND clientNumber NOT GLOB '*__*'),
    firstName TEXT NOT NULL
        CONSTRAINT chk_client_firstname_nonblank
        CHECK (length(trim(firstName, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_client_firstname_no_nul
        CHECK (instr(firstName, char(0)) = 0),
    lastName TEXT NOT NULL
        CONSTRAINT chk_client_lastname_nonblank
        CHECK (length(trim(lastName, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_client_lastname_no_nul
        CHECK (instr(lastName, char(0)) = 0),
    homeAddress TEXT
        CONSTRAINT chk_client_homeaddress_nonblank
        CHECK (length(trim(homeAddress, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_client_homeaddress_no_nul
        CHECK (instr(homeAddress, char(0)) = 0),
    phoneNumber TEXT
        CONSTRAINT chk_client_phonenumber_no_nul
        CHECK (instr(phoneNumber, char(0)) = 0)
        CONSTRAINT chk_client_phonenumber_format
        CHECK (length(phoneNumber) BETWEEN 2 AND 16 AND phoneNumber GLOB '+[1-9]*' AND substr(phoneNumber, 2) NOT GLOB '*[^0-9]*'),
    dateOfBirth TEXT
        CONSTRAINT chk_client_dateofbirth_calendar
        CHECK (CASE
            WHEN dateOfBirth IS NULL THEN 1
            WHEN instr(dateOfBirth, char(0)) <> 0 THEN 0
            WHEN dateOfBirth NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN 0
            WHEN substr(dateOfBirth, 1, 4) = '0000' THEN 0
            ELSE date(dateOfBirth, '+0 days') IS NOT NULL
                 AND date(dateOfBirth, '+0 days') = dateOfBirth
        END),
    drivingLicenseNumber TEXT COLLATE NOCASE NOT NULL UNIQUE
        CONSTRAINT chk_client_drivinglicensenumber_nonempty
        CHECK (length(drivingLicenseNumber) > 0)
        CONSTRAINT chk_client_drivinglicensenumber_no_nul
        CHECK (instr(drivingLicenseNumber, char(0)) = 0)
        CONSTRAINT chk_client_drivinglicensenumber_printable_ascii
        CHECK (drivingLicenseNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_client_drivinglicensenumber_uppercase
        CHECK (drivingLicenseNumber = UPPER(drivingLicenseNumber) COLLATE BINARY)
        CONSTRAINT chk_client_drivinglicensenumber_underscores
        CHECK (drivingLicenseNumber NOT GLOB '_*' AND drivingLicenseNumber NOT GLOB '*_' AND drivingLicenseNumber NOT GLOB '*__*')
) STRICT;

CREATE TABLE IF NOT EXISTS Vehicle (
    registrationNumber TEXT COLLATE NOCASE NOT NULL PRIMARY KEY
        CONSTRAINT chk_vehicle_registrationnumber_nonempty
        CHECK (length(registrationNumber) > 0)
        CONSTRAINT chk_vehicle_registrationnumber_no_nul
        CHECK (instr(registrationNumber, char(0)) = 0)
        CONSTRAINT chk_vehicle_registrationnumber_printable_ascii
        CHECK (registrationNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_vehicle_registrationnumber_uppercase
        CHECK (registrationNumber = UPPER(registrationNumber) COLLATE BINARY)
        CONSTRAINT chk_vehicle_registrationnumber_underscores
        CHECK (registrationNumber NOT GLOB '_*' AND registrationNumber NOT GLOB '*_' AND registrationNumber NOT GLOB '*__*'),
    model TEXT NOT NULL
        CONSTRAINT chk_vehicle_model_nonblank
        CHECK (length(trim(model, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_vehicle_model_no_nul
        CHECK (instr(model, char(0)) = 0),
    make TEXT NOT NULL
        CONSTRAINT chk_vehicle_make_nonblank
        CHECK (length(trim(make, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_vehicle_make_no_nul
        CHECK (instr(make, char(0)) = 0),
    engineSize REAL
        CONSTRAINT chk_vehicle_enginesize_positive
        CHECK (engineSize > 0)
        CONSTRAINT chk_vehicle_enginesize_finite
        CHECK (engineSize BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308),
    capacity INTEGER
        CONSTRAINT chk_vehicle_capacity_positive
        CHECK (capacity > 0),
    currentMileage INTEGER
        CONSTRAINT chk_vehicle_currentmileage_nonnegative
        CHECK (currentMileage >= 0),
    dailyHireRate REAL NOT NULL
        CONSTRAINT chk_vehicle_dailyhirerate_positive
        CHECK (dailyHireRate > 0)
        CONSTRAINT chk_vehicle_dailyhirerate_finite
        CHECK (dailyHireRate BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308),
    outletNumber TEXT COLLATE NOCASE NOT NULL
        CONSTRAINT chk_vehicle_outletnumber_nonempty
        CHECK (length(outletNumber) > 0)
        CONSTRAINT chk_vehicle_outletnumber_no_nul
        CHECK (instr(outletNumber, char(0)) = 0)
        CONSTRAINT chk_vehicle_outletnumber_printable_ascii
        CHECK (outletNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_vehicle_outletnumber_uppercase
        CHECK (outletNumber = UPPER(outletNumber) COLLATE BINARY)
        CONSTRAINT chk_vehicle_outletnumber_underscores
        CHECK (outletNumber NOT GLOB '_*' AND outletNumber NOT GLOB '*_' AND outletNumber NOT GLOB '*__*'),
    FOREIGN KEY (outletNumber) REFERENCES Outlet(outletNumber)
        ON DELETE RESTRICT ON UPDATE CASCADE
) STRICT;

CREATE TABLE IF NOT EXISTS Staff (
    staffNumber TEXT COLLATE NOCASE NOT NULL PRIMARY KEY
        CONSTRAINT chk_staff_staffnumber_nonempty
        CHECK (length(staffNumber) > 0)
        CONSTRAINT chk_staff_staffnumber_no_nul
        CHECK (instr(staffNumber, char(0)) = 0)
        CONSTRAINT chk_staff_staffnumber_printable_ascii
        CHECK (staffNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_staff_staffnumber_uppercase
        CHECK (staffNumber = UPPER(staffNumber) COLLATE BINARY)
        CONSTRAINT chk_staff_staffnumber_underscores
        CHECK (staffNumber NOT GLOB '_*' AND staffNumber NOT GLOB '*_' AND staffNumber NOT GLOB '*__*'),
    firstName TEXT NOT NULL
        CONSTRAINT chk_staff_firstname_nonblank
        CHECK (length(trim(firstName, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_staff_firstname_no_nul
        CHECK (instr(firstName, char(0)) = 0),
    lastName TEXT NOT NULL
        CONSTRAINT chk_staff_lastname_nonblank
        CHECK (length(trim(lastName, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_staff_lastname_no_nul
        CHECK (instr(lastName, char(0)) = 0),
    homeAddress TEXT
        CONSTRAINT chk_staff_homeaddress_nonblank
        CHECK (length(trim(homeAddress, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_staff_homeaddress_no_nul
        CHECK (instr(homeAddress, char(0)) = 0),
    homePhoneNumber TEXT
        CONSTRAINT chk_staff_homephonenumber_no_nul
        CHECK (instr(homePhoneNumber, char(0)) = 0)
        CONSTRAINT chk_staff_homephonenumber_format
        CHECK (length(homePhoneNumber) BETWEEN 2 AND 16 AND homePhoneNumber GLOB '+[1-9]*' AND substr(homePhoneNumber, 2) NOT GLOB '*[^0-9]*'),
    dateOfBirth TEXT
        CONSTRAINT chk_staff_dateofbirth_calendar
        CHECK (CASE
            WHEN dateOfBirth IS NULL THEN 1
            WHEN instr(dateOfBirth, char(0)) <> 0 THEN 0
            WHEN dateOfBirth NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN 0
            WHEN substr(dateOfBirth, 1, 4) = '0000' THEN 0
            ELSE date(dateOfBirth, '+0 days') IS NOT NULL
                 AND date(dateOfBirth, '+0 days') = dateOfBirth
        END),
    sex TEXT NOT NULL
        CONSTRAINT chk_staff_sex_code
        CHECK (sex IN ('M', 'F', 'O')),
    dateJoined TEXT
        CONSTRAINT chk_staff_datejoined_calendar
        CHECK (CASE
            WHEN dateJoined IS NULL THEN 1
            WHEN instr(dateJoined, char(0)) <> 0 THEN 0
            WHEN dateJoined NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN 0
            WHEN substr(dateJoined, 1, 4) = '0000' THEN 0
            ELSE date(dateJoined, '+0 days') IS NOT NULL
                 AND date(dateJoined, '+0 days') = dateJoined
        END),
    jobTitle TEXT NOT NULL
        CONSTRAINT chk_staff_jobtitle_nonblank
        CHECK (length(trim(jobTitle, char(9,10,11,12,13,32))) > 0)
        CONSTRAINT chk_staff_jobtitle_no_nul
        CHECK (instr(jobTitle, char(0)) = 0),
    salary REAL
        CONSTRAINT chk_staff_salary_nonnegative
        CHECK (salary >= 0)
        CONSTRAINT chk_staff_salary_finite
        CHECK (salary BETWEEN -1.7976931348623157e308 AND 1.7976931348623157e308),
    outletNumber TEXT COLLATE NOCASE NOT NULL
        CONSTRAINT chk_staff_outletnumber_nonempty
        CHECK (length(outletNumber) > 0)
        CONSTRAINT chk_staff_outletnumber_no_nul
        CHECK (instr(outletNumber, char(0)) = 0)
        CONSTRAINT chk_staff_outletnumber_printable_ascii
        CHECK (outletNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_staff_outletnumber_uppercase
        CHECK (outletNumber = UPPER(outletNumber) COLLATE BINARY)
        CONSTRAINT chk_staff_outletnumber_underscores
        CHECK (outletNumber NOT GLOB '_*' AND outletNumber NOT GLOB '*_' AND outletNumber NOT GLOB '*__*'),
    FOREIGN KEY (outletNumber) REFERENCES Outlet(outletNumber)
        ON DELETE RESTRICT ON UPDATE CASCADE
) STRICT;

CREATE TABLE IF NOT EXISTS HireAgreement (
    hireNumber TEXT COLLATE NOCASE NOT NULL PRIMARY KEY
        CONSTRAINT chk_hireagreement_hirenumber_nonempty
        CHECK (length(hireNumber) > 0)
        CONSTRAINT chk_hireagreement_hirenumber_no_nul
        CHECK (instr(hireNumber, char(0)) = 0)
        CONSTRAINT chk_hireagreement_hirenumber_printable_ascii
        CHECK (hireNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_hireagreement_hirenumber_uppercase
        CHECK (hireNumber = UPPER(hireNumber) COLLATE BINARY)
        CONSTRAINT chk_hireagreement_hirenumber_underscores
        CHECK (hireNumber NOT GLOB '_*' AND hireNumber NOT GLOB '*_' AND hireNumber NOT GLOB '*__*'),
    clientNumber TEXT COLLATE NOCASE NOT NULL
        CONSTRAINT chk_hireagreement_clientnumber_nonempty
        CHECK (length(clientNumber) > 0)
        CONSTRAINT chk_hireagreement_clientnumber_no_nul
        CHECK (instr(clientNumber, char(0)) = 0)
        CONSTRAINT chk_hireagreement_clientnumber_printable_ascii
        CHECK (clientNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_hireagreement_clientnumber_uppercase
        CHECK (clientNumber = UPPER(clientNumber) COLLATE BINARY)
        CONSTRAINT chk_hireagreement_clientnumber_underscores
        CHECK (clientNumber NOT GLOB '_*' AND clientNumber NOT GLOB '*_' AND clientNumber NOT GLOB '*__*'),
    registrationNumber TEXT COLLATE NOCASE NOT NULL
        CONSTRAINT chk_hireagreement_registrationnumber_nonempty
        CHECK (length(registrationNumber) > 0)
        CONSTRAINT chk_hireagreement_registrationnumber_no_nul
        CHECK (instr(registrationNumber, char(0)) = 0)
        CONSTRAINT chk_hireagreement_registrationnumber_printable_ascii
        CHECK (registrationNumber NOT GLOB '*[^!-~]*')
        CONSTRAINT chk_hireagreement_registrationnumber_uppercase
        CHECK (registrationNumber = UPPER(registrationNumber) COLLATE BINARY)
        CONSTRAINT chk_hireagreement_registrationnumber_underscores
        CHECK (registrationNumber NOT GLOB '_*' AND registrationNumber NOT GLOB '*_' AND registrationNumber NOT GLOB '*__*'),
    hireStartDate TEXT NOT NULL
        CONSTRAINT chk_hireagreement_hirestartdate_calendar
        CHECK (CASE
            WHEN hireStartDate IS NULL THEN 1
            WHEN instr(hireStartDate, char(0)) <> 0 THEN 0
            WHEN hireStartDate NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN 0
            WHEN substr(hireStartDate, 1, 4) = '0000' THEN 0
            ELSE date(hireStartDate, '+0 days') IS NOT NULL
                 AND date(hireStartDate, '+0 days') = hireStartDate
        END),
    hireEndDate TEXT NOT NULL
        CONSTRAINT chk_hireagreement_hireenddate_calendar
        CHECK (CASE
            WHEN hireEndDate IS NULL THEN 1
            WHEN instr(hireEndDate, char(0)) <> 0 THEN 0
            WHEN hireEndDate NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN 0
            WHEN substr(hireEndDate, 1, 4) = '0000' THEN 0
            ELSE date(hireEndDate, '+0 days') IS NOT NULL
                 AND date(hireEndDate, '+0 days') = hireEndDate
        END),
    mileageBeforeHire INTEGER NOT NULL
        CONSTRAINT chk_hireagreement_mileagebeforehire_nonnegative
        CHECK (mileageBeforeHire >= 0),
    mileageAfterHire INTEGER,
    CONSTRAINT chk_hireagreement_date_order
        CHECK (hireEndDate >= hireStartDate),
    CONSTRAINT chk_hireagreement_mileage_order
        CHECK (mileageAfterHire >= mileageBeforeHire),
    FOREIGN KEY (clientNumber) REFERENCES Client(clientNumber)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (registrationNumber) REFERENCES Vehicle(registrationNumber)
        ON DELETE RESTRICT ON UPDATE CASCADE
) STRICT;
