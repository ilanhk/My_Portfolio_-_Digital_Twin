BEGIN;

-- Bring conversations in line with the model and allow guest owners.
-- A conversation belongs to either a signed-in user or a guest (hashed cookie token).
ALTER TABLE conversations
    ALTER COLUMN user_id DROP NOT NULL,
    ALTER COLUMN title SET NOT NULL,
    ADD COLUMN IF NOT EXISTS summary TEXT,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ADD COLUMN guest_token_hash CHAR(64) UNIQUE,
    ADD CONSTRAINT conversations_owner_check
        CHECK ((user_id IS NULL) <> (guest_token_hash IS NULL));

-- Role says who wrote a message, so user_id is optional (NULL for guests)
ALTER TABLE messages
    ADD COLUMN IF NOT EXISTS user_id BIGINT REFERENCES users(id),
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ADD COLUMN prompt_tokens INTEGER,
    ADD COLUMN completion_tokens INTEGER,
    ADD CONSTRAINT messages_role_check CHECK (role IN ('user', 'assistant'));

CREATE INDEX IF NOT EXISTS messages_conversation_id_id_idx
    ON messages (conversation_id, id);
CREATE INDEX messages_created_at_idx ON messages (created_at);

CREATE TABLE IF NOT EXISTS unknown_questions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id BIGINT NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMIT;
