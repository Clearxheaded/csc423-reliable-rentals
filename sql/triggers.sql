-- AFTER validation of resulting rows (TDSM).

CREATE TRIGGER IF NOT EXISTS trg_client_dob_insert
AFTER INSERT ON Client
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Client date of birth must precede the current date.');
END;

CREATE TRIGGER IF NOT EXISTS trg_client_dob_update
AFTER UPDATE OF dateOfBirth ON Client
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Client date of birth must precede the current date.');
END;

CREATE TRIGGER IF NOT EXISTS trg_staff_dob_insert
AFTER INSERT ON Staff
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Staff date of birth must precede the current date.');
END;

CREATE TRIGGER IF NOT EXISTS trg_staff_dob_update
AFTER UPDATE OF dateOfBirth ON Staff
FOR EACH ROW
WHEN NEW.dateOfBirth >= date('now')
BEGIN
    SELECT RAISE(ABORT, 'Staff date of birth must precede the current date.');
END;

CREATE TRIGGER IF NOT EXISTS trg_hire_overlap_insert
AFTER INSERT ON HireAgreement
FOR EACH ROW
WHEN EXISTS (
    SELECT 1 FROM HireAgreement
    WHERE registrationNumber = NEW.registrationNumber
      AND hireNumber <> NEW.hireNumber
      AND NEW.hireStartDate <= hireEndDate
      AND NEW.hireEndDate >= hireStartDate
)
BEGIN
    SELECT RAISE(ABORT, 'Vehicle hire agreements cannot overlap.');
END;

CREATE TRIGGER IF NOT EXISTS trg_hire_overlap_update
AFTER UPDATE OF registrationNumber, hireStartDate, hireEndDate ON HireAgreement
FOR EACH ROW
WHEN EXISTS (
    SELECT 1 FROM HireAgreement
    WHERE registrationNumber = NEW.registrationNumber
      AND hireNumber <> NEW.hireNumber
      AND NEW.hireStartDate <= hireEndDate
      AND NEW.hireEndDate >= hireStartDate
)
BEGIN
    SELECT RAISE(ABORT, 'Vehicle hire agreements cannot overlap.');
END;
