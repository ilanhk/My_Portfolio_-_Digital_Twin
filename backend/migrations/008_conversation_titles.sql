ALTER TABLE conversations
    ADD COLUMN title_generated boolean NOT NULL DEFAULT true,
    ADD COLUMN title_generated_at timestamptz,
    ADD COLUMN title_prompt_tokens integer,
    ADD COLUMN title_completion_tokens integer;

ALTER TABLE conversations ALTER COLUMN title_generated SET DEFAULT false;
