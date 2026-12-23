BEGIN;

ALTER TABLE projects
    ADD COLUMN tech_stack JSONB NOT NULL DEFAULT '{}'::jsonb;

COMMIT;