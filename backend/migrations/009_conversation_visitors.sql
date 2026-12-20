BEGIN;

ALTER TABLE conversations
    ADD COLUMN visitor_id BIGINT REFERENCES visitors(id) ON DELETE SET NULL;

CREATE INDEX conversations_visitor_id_idx ON conversations (visitor_id);

COMMIT;
