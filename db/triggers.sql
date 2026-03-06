CREATE OR REPLACE FUNCTION log_password_change()
RETURNS TRIGGER AS $$
DECLARE
    forgot_setting TEXT;
    is_forgot BOOLEAN := FALSE;
BEGIN
    IF NEW.encrypted_password IS DISTINCT FROM OLD.encrypted_password THEN
        -- Read custom GUC to determine whether this change was initiated via a Forgot Password flow.
        forgot_setting := current_setting('app.password_change_initiated_by_forgot', true);

        IF forgot_setting IS NOT NULL THEN
            forgot_setting := lower(forgot_setting);
            IF forgot_setting IN ('true', 't', 'on', '1', 'yes', 'y') THEN
                is_forgot := TRUE;
            END IF;
        END IF;

        INSERT INTO password_changes (user_id, initiated_by_forgot)
        VALUES (NEW.id, is_forgot);
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS log_password_change ON users;

CREATE TRIGGER log_password_change
AFTER UPDATE OF encrypted_password ON users
FOR EACH ROW
EXECUTE FUNCTION log_password_change();

