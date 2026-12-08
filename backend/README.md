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
Secure cookies require HTTPS; use a local HTTPS setup for browser testing.
Logout deletes the browser cookie but does not revoke a copied JWT. Login throttling is per
email; add an edge/IP rate limit and monitoring before public deployment.
Email verification requires a working frontend verification link and an email
resend flow; both are not implemented yet.

User profile routes restrict access to the signed-in user's own account; the
user list and deletion are owner-only. Project reads are public and project
writes are owner-only. Message routes require login and restrict access to the
user's conversations. `GET /messages/owner/{conversation_id}` is owner-only
and can also read guest conversations. The visitors router remains unregistered.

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

The recruiter-profile tool in `app\ai\tools\update_recruiter_profile.py` is not
connected to the agent or a chat endpoint yet. A future dispatcher must validate
model arguments with `RecruiterProfileInput` and supply the authenticated user
ID and consent from trusted server-side context, never from the model. Guests
must provide a full name and email; existing guest emails are not linked to or
updated. Signed-in users only fill null profile fields. The tool commits writes;
the caller must manage the session and rollback after database errors.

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
