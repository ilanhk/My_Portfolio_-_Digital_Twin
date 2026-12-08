BEGIN;

CREATE TABLE recruiter_contacts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_user_id BIGINT NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,
    conversation_id BIGINT NOT NULL UNIQUE
        REFERENCES conversations(id) ON DELETE CASCADE,
    name VARCHAR(255),
    company VARCHAR(255),
    job_title VARCHAR(255),
    hiring_for VARCHAR(500),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX recruiter_contacts_owner_user_id_idx
    ON recruiter_contacts (owner_user_id);

COMMIT;
