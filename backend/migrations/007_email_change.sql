BEGIN;

ALTER TABLE verification_tokens
    DROP CONSTRAINT verification_tokens_purpose_check;
ALTER TABLE verification_tokens
    ADD CONSTRAINT verification_tokens_purpose_check
    CHECK (purpose IN ('verify_email', 'reset_password', 'change_email'));

COMMIT;
