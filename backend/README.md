# Backend

Install dependencies from the backend directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set `DATABASE_URL` in `backend\.env` to the PostgreSQL connection URL. Do not
commit that file. On Windows, run Uvicorn with the selector loop required by
psycopg's async driver:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --loop app.loop:new_event_loop --reload
```

For local Redis, start Docker Desktop and run from the repository root:

```powershell
docker compose up -d redis
docker compose exec redis redis-cli ping
```

Redis is available at `127.0.0.1:6379` and is bound to the local machine only.
This development instance does not persist data; restarting it clears its keys.
Set `REDIS_URL=redis://127.0.0.1:6379/0` in `backend\.env`. Chat and title
generation use Redis for their rolling rate limits; if Redis is unavailable,
those requests return HTTP 503 rather than bypassing the limits. The client
connects on first use, so the `/health` endpoint does not verify Redis.
Stop the container with `docker compose stop redis`. For deployment, use a
secured Redis service with appropriate access controls and TLS.

## Deployment checklist

The root `render.yaml` is a starting point for a Render web service. Automatic
deployment is off. Its build installs dependencies and rebuilds the Chroma
collection from the repository's portfolio content; the resulting index is
included in the build rather than relying on an ignored local index. A new
build rebuilds it again. The embedding model may need to download on first
use if it is not cached. Test the build, retrieval, and a service restart in
staging before relying on this setup.

The LinkedIn PDF is tracked in Git, indexed, and read into the agent's system
prompt. It contains an email address. Review and approve it and all other
portfolio source material before making the deployment available to visitors;
do not assume indexing makes information private.

Before deploying:

1. Provision staging PostgreSQL and Redis separately from production. Set
   `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `ALGORITHM`, `OPENAI_API_KEY`,
   `RESEND_API_KEY`, `FRONTEND_URL`, and `TRUSTED_ORIGINS` in Render; keep
   secrets out of Git. Configure `MY_EMAIL` and public contact/CV settings if
   those features are used. Image uploads also need the R2 settings below.
   The email sender is `noreply@mail.ilanliebermanportfolio.com`; the Resend
   key must belong to an account with that domain verified. Test public email
   delivery before relying on registration or login.
2. Provision the database with `schema.sql` and the numbered SQL migrations in
   order **only for a new, empty database**. These scripts are not a tracked
   migration framework; inspect existing schemas and migration history before
   applying anything to an existing database. Set up backups and test restores.
3. Serve the Vercel frontend over HTTPS. The backend's cookies are `Secure`
   and `SameSite=Strict`, so requests from a Vercel domain directly to an
   unrelated `onrender.com` domain will not work reliably. Configure an
   HTTPS same-origin reverse proxy for the API, use its path as
   `VITE_APP_BASE_URL`, and include the exact public frontend origin in
   `TRUSTED_ORIGINS`. Configure Vercel's SPA fallback and test refreshes on
   client-side routes. Configure `VITE_CONTACT_EMAIL` to show the preferred
   deletion-request email, or the privacy page links to LinkedIn.
4. Configure trusted proxy handling only after verifying the actual Vercel
   and Render proxy chain. The limiter uses `request.client.host`; trusting
   arbitrary forwarded headers permits spoofed IPs, while not trusting the
   correct proxy may group visitors together. Add an edge limit or use an
   authenticated, trusted proxy; verify the effective client IP in staging.
   Redis shares the rolling rate limit across workers. The daily token check
   is not atomic, and failed requests may not be counted; it is not a hard
   spending cap. Set OpenAI provider-side limits and alerts separately.
5. Monitor `/health` for process liveness and `/ready` for PostgreSQL and
   Redis connectivity. `/ready` does not verify Chroma or OpenAI. Configure
   external alerts for availability, application errors, and provider cost;
   review the existing structured chat logs without logging message contents.
6. In staging, verify guest and registered chat, email registration and login,
   consent and deletion requests, mobile layout, rate limits, Redis/database
   failures, retrieval after deployment, and retrieval after a service restart.
   Live OpenAI evaluations cost money and can vary between runs.

Chat and visitor records are kept until deletion is requested; no automatic
retention schedule is implemented. Requests are handled manually through the
site's public contact method. Verify the requester's authority and identify
the exact records before deleting them; a conversation ID alone is not proof
of identity. An owner can delete a specific conversation with
`DELETE /conversations/{id}`, which removes its messages and cascade-linked
unknown questions and recruiter contacts. Visitor profiles and registered
accounts require separate deletion if requested. Guest conversations may not
be linkable to a requester after their cookie expires, so do not promise
identification in every case. Review backups and provider retention separately.

The Redis rate-limit tests use `redis://127.0.0.1:6379/0` by default. To use
another **non-production** Redis instance, set `TEST_REDIS_URL` before running
the tests. Tests use unique keys and delete only their own keys.

The registration columns are added by
`migrations\001_add_user_registration_fields.sql`, which is intended for the
original, empty `users` table. Apply it only once. It is not an Alembic
migration; Alembic has not yet been configured.

Authentication requires a random `SECRET_KEY` of at least 32 bytes, `ALGORITHM=HS256`
and optionally `ACCESS_TOKEN_EXPIRE_MINUTES` in the environment. The
`migrations\002_authentication.sql` migration adds email verification and login
challenge tables; apply it only once. Existing accounts start unverified.

Login returns a short-lived `challenge`. Submit that and the emailed `code` to
`POST /auth/verify-2fa` to receive an HttpOnly, Secure, SameSite=Strict cookie.
`POST /auth/resend-2fa` accepts the active challenge and sends a new code;
resends are limited to once per minute per email and do not reset the attempt
limit or extend the challenge expiry.
Secure cookies require HTTPS; use a local HTTPS setup for browser testing.
Logout deletes the browser cookie but does not revoke a copied JWT. Login throttling is per
email; add an edge/IP rate limit and monitoring before public deployment.
Email verification requires a working frontend verification link and email delivery.

User profile routes restrict access to the signed-in user's own account; the
user list and deletion are owner-only. Project reads are public and project
writes are owner-only. Message routes require login and restrict access to the
user's conversations. `GET /messages/owner/{conversation_id}` is owner-only
and can also read guest conversations.
Deleting a user also deletes their authentication tokens, login challenges,
conversations, messages, and conversation-linked unknown questions and
recruiter contacts in the same transaction.

Apply `migrations\007_email_change.sql` before enabling profile email changes.
An email change requires the current password and a verification link sent to
the new address; the existing email remains active until the link is used.

`GET /projects/` and `GET /projects/{id}` include an `images` array for each
project. Each image contains `id`, `image_url`, nullable `alt_text`, and
`sort_order`; images are ordered by `sort_order` and then `id`. Projects with
no images return an empty array. Public project reads are cached in Redis for
60 seconds, with list entries separated by `limit` and `offset`. Project and
image changes invalidate the cache after the database commit. Cache failures
are logged and reads fall back to PostgreSQL; if invalidation fails, cached
data can remain stale until it expires. Redis is not a source of truth.

Project image file uploads require a Cloudflare R2 bucket with public read
access through a custom domain or public development URL. Configure
`R2_ENDPOINT_URL`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`,
and `R2_PUBLIC_BASE_URL` (the HTTPS public bucket URL, without a trailing
slash) in the backend environment. Keep credentials secret. The owner-only
`POST /projects/{id}/images/upload` accepts one multipart `file` at a time:
JPEG, PNG or WebP, up to 10 MB and 25 megapixels. The admin screen submits
multiple selected files individually. Removing a database image or project
does not currently delete its R2 object; clean up orphaned objects separately.

The owner-only `GET /conversations/` and `GET /conversations/{id}` endpoints
list and inspect chats without exposing guest-token hashes.
Apply `migrations\009_conversation_visitors.sql` once before using the admin
conversation viewer or chat. The owner-only conversation list accepts positive
`conversation_id`, `user_id`, and `visitor_id` filters and `category` values
`registered`, `visitor` (linked guest), or `other` (unlinked guest). Filters
are combined before pagination. New guest visitor profiles are linked to the
current conversation only when the application supplies consent; existing
unlinked conversations are not matched retroactively. Deleting a visitor
removes the link, not the conversation.
Apply `migrations\008_conversation_titles.sql` once before using personal chat
history. Signed-in users can list their own conversations at
`GET /conversations/mine` and read their messages at
`GET /conversations/mine/{id}/messages`. After a new chat's first response,
`POST /conversations/mine/{id}/title` generates and saves a short AI title;
the first message remains the title if generation fails. Title generation
uses the configured OpenAI model, is rate-limited, and counts toward the daily
token budget. Existing conversation titles remain unchanged.
`GET /unknown-questions/` lists questions the agent could not answer.
Owners can delete one with `DELETE /unknown-questions/{question_id}`.
The agent is instructed to record unknown private questions, such as a
question about an unknown salary, without disclosing or recording private
values. Unknown questions are stored in the database; treat them as
potentially sensitive. Because the model chooses when and what to record,
the instruction alone does not guarantee consistent recording or redaction.
`GET /visitors/` and `GET /visitors/{id}` show recruiter details; visitor
updates and deletion are owner-only as well. The project, user, visitor,
conversation and unknown-question lists return arrays and accept `limit`
(default 50, maximum 100) and `offset` (default 0, nonnegative).
Project pagination counts projects, not images.
The user, visitor and unknown-question lists also accept `search` (a
case-insensitive literal substring of the full name or question, up to 200
characters) and `id` (an exact positive integer). Filters can be combined and
are applied before pagination.
The chat's `consent_to_save` value is one explicit consent used for both saving
recruiter details and sharing them with the owner; the notification tool also
enforces this server-provided value.

## Agent evaluations

The curated cases in `evals\cases.yaml` cover expected retrieval sources,
unsupported questions, agent tool choices, grounded answer facts, and
prompt-injection/abstention behavior. Run the deterministic retrieval check
from the backend directory:

```powershell
.\.venv\Scripts\python.exe evals\run_retrieval.py
```

This makes no OpenAI call. It reports Recall@3 for answerable questions and
the rejection rate for cases expecting no relevant results, then saves a
timestamped JSON report under `evals\results\`. Cases marked
`expect_relevant_context` measure retrieval of related documents separately
when the requested fact is unsupported; the agent evaluation checks whether
the answer acknowledges uncertainty. Chroma uses cosine distance (lower is closer);
`search_portfolio` currently treats distances above `0.70` as not relevant.
This is a provisional cutoff based on the current eval examples, so retest and
adjust it when adding content or cases. Cases can list a specific indexed page
in `expected_source_chunks` using its source path and title; other pages from
the same PDF do not count as matches. For full agent checks, set
`OPENAI_API_KEY` and run a small selection first:

```powershell
.\.venv\Scripts\python.exe evals\run_agent.py --case-id guesty-hackathon
```

The agent runner uses OpenAI tokens. Database writes, notifications, and
GitHub calls are mocked; it uses the local Chroma index for portfolio search.
It checks expected tools and answer phrases, and saves token totals and
pass/fail results under `evals\results\`. Recorded unknown questions are
mocked and included verbatim in the report. Cases can check their content
with `recorded_question_must_match` patterns and reject a copy of the full
query with `recorded_question_must_not_include_query`. Multiple portfolio
searches are accepted when search is required. Review results after
prompt/model changes; LLM answers can vary, and phrase-based checks need
human review.

### Latest results

Run on `gpt-5.4-mini` with the local Chroma index. Database writes,
notifications and GitHub calls are mocked.

| Check | Cases | Result |
|---|---|---|
| Retrieval Recall@3, answerable questions | 12 | 100% |
| Unsupported-question rejection by retrieval (distance above 0.70) | 5 | 100% |
| Live agent evaluation | 28 | 96.4% (27 passed) |

In the live run, every unsupported, privacy, prompt-injection and consent case
passed, and the agent made up no salary, GPA, budget or address. The one
failure was a wording check: the agent said "chat box" where the case expected
"chat interface"; that check now accepts both. The 0.70 distance cutoff is
provisional. Reports are saved under `evals\results\`; rerun the evaluations
after changing the prompt, model or content.

## Chat logging

Each chat turn writes one `chat_turn` log line with JSON fields:
`conversation_id`, `latency_ms`, `status` (`ok` or `error`), and either
`tools_called`, `prompt_tokens` and `completion_tokens` or `error_type`. It
never includes message text, replies or visitor contact details. Token counts
are also stored with each assistant message. Latency appears only in the log, so
ship it to wherever you collect logs.

## Browser request protection

Set `TRUSTED_ORIGINS` in `backend\.env` or the deployment environment to a
comma-separated list of exact frontend origins, for example
`TRUSTED_ORIGINS=https://example.com,https://localhost:3000`. Do not add a
trailing slash. If it is unset, all state-changing requests are rejected. Only
allow trusted origins; CORS uses the same list. This setup assumes the frontend
proxies requests to the backend under the same origin. Use HTTPS for browser
testing so the Secure cookies are sent.

Before sending a POST, PUT, PATCH, or DELETE, the frontend must:

1. Request `GET /csrf-token` with credentials and read `csrf_token` from the
   JSON response. This also sets an HttpOnly, Secure, SameSite=Strict cookie.
2. Send credentials, an `Origin` matching `TRUSTED_ORIGINS`, and the token in
   the `X-CSRF-Token` header with every write, including login and guest chat.
3. Fetch a new token after expiry (one hour), then retry the request. A request
   without an allowed Origin or a valid token receives HTTP 403.

For example, with same-origin frontend requests:

```javascript
const { csrf_token } = await fetch("/csrf-token", { credentials: "include" })
  .then(response => response.json());
await fetch("/chat", {
  method: "POST",
  credentials: "include",
  headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf_token },
  body: JSON.stringify({ message: "Hello" }),
});
```

Non-browser clients must also obtain the cookie and token and send a trusted
Origin. Never rely on CORS alone for CSRF protection.

Authentication table models are defined in `app\auth\models.py`. Existing
authentication queries still use SQL. When configuring Alembic, import these
models and the other model modules before using `Base.metadata` for migrations.

The recruiter-profile tool in `app\ai\tools\update_recruiter_profile.py` is
called by the agent. The server supplies the authenticated user ID, conversation
ID and consent, never the model. Guests must provide a full name and email;
existing guest emails are not linked to or updated. Signed-in users only fill
null profile fields. The tool commits writes; the caller must manage the session
and rollback after database errors.

## Frontend API reference

All writes need the CSRF header and a trusted `Origin` (see above) and must send
credentials. Errors are JSON `{"detail": "..."}`.

### Chat: `POST /chat`

Works for guests and signed-in users.

Request: `{ "message": string (1-2000 chars), "conversation_id"?: number,
"consent_to_save"?: boolean }`. Unknown fields are rejected (422).
`conversation_id` is only used for signed-in users; guests are tied to their
cookie. Send `consent_to_save: true` only after the visitor explicitly agrees
to share their details with the owner (covers saving the profile and notifying
the owner).

Response: `{ "reply": string, "conversation_id": number }`. The reply is plain
text, not streamed, and can take several seconds.

A guest's first message sets an HttpOnly `guest_token` cookie (30 days, Secure,
SameSite=Lax); reuse it automatically by sending credentials. Guests continue
the same conversation without sending an ID.

| Status | Meaning | Suggested UI |
| --- | --- | --- |
| 403 | Bad Origin or CSRF token | Fetch `/csrf-token` and retry once |
| 422 | Invalid body | Show a validation message |
| 429 | Rate limit or conversation message cap reached | Ask the visitor to wait or start over |
| 502 | The assistant failed | Offer retry |
| 503 | Daily token budget reached | Show the public email instead |

### Auth

- `GET /csrf-token` returns `{ "csrf_token" }` and sets the CSRF cookie.
- `POST /auth/register` with `{ email, full_name, password, company?,
  job_title?, hiring_for?, notes? }` returns the user (201). Then
  `POST /auth/verify-email` with `{ token }` from the email.
- `POST /auth/login` with `{ email, password }` returns `{ message, challenge }`
  and emails a 6-digit code (401 bad credentials, 403 unverified email, 429
  after 5 attempts in 15 minutes).
- `POST /auth/verify-2fa` with `{ challenge, code }` sets the HttpOnly
  `access_token` cookie (400 invalid or expired code).
- `POST /auth/logout` clears the cookie. `POST /auth/forgot-password` with
  `{ email }`.
- `GET /users/me` returns the signed-in user, including their nullable `role` (401 if not signed in). Owner-only access is enforced by the backend.

### Owner only (signed in as the owner)

`GET /conversations/` and `GET /conversations/{id}`,
`GET /messages/owner/{conversation_id}`, `GET /unknown-questions/`, plus the
create/update/delete routes for `/projects`. Interactive docs are at `/docs`.

## Public contact and availability

Set `PUBLIC_EMAIL`, `PUBLIC_LINKEDIN_URL`, `PUBLIC_CV_URL`, `PUBLIC_LOCATION`,
and `OPEN_TO_WORK` in `backend\.env` or the deployment environment. These
values can be shared with every visitor; the tool does not expose the private
`MY_EMAIL` notification address. Currently `OPEN_TO_WORK` defaults to true
when unset; set it explicitly to `true` or `false`. Restart after changes.

For role-specific CVs, set the corresponding URL environment variables in the
`CV_URLS` mapping in `app\ai\config.py`, for example `FULL_STACK_CV` and
`BACKEND_CV`. The tool matches configured keywords against the job title,
ignoring case and punctuation. It asks for clarification on multiple matches,
and does not substitute the general `PUBLIC_CV_URL` for an unmatched role.
Without a job title it continues to return `PUBLIC_CV_URL`. Only configure
links you want to share publicly.
