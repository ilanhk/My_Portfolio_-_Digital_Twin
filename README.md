# AI Digital Twin

An in-progress portfolio with an AI assistant that answers questions about my
experience, projects, and skills. The app uses React, FastAPI, PostgreSQL,
Redis, Chroma, and the OpenAI SDK.

## Screenshots

Portfolio introduction and chat interface, captured locally without a backend
connection:

![Portfolio introduction](docs/screenshots/portfolio.png)
![Chat interface](docs/screenshots/chat.png)

## Architecture

```mermaid
flowchart LR
    Visitor --> React
    React -->|chat| FastAPI
    FastAPI -->|history| PostgreSQL
    FastAPI -->|rate limits and project cache| Redis
    FastAPI -->|tool calling| OpenAI
    FastAPI -->|portfolio search| Chroma
    Chroma -->|built from| Portfolio[Portfolio files and LinkedIn PDF]
```

The model may request portfolio search and other application tools. The
backend executes those tools and returns the result to the model. The answer
and conversation are stored in PostgreSQL. The assistant can be wrong and is
not a substitute for confirming important details with me.

## Local setup

1. Install Python, Node.js, Docker Desktop, and PostgreSQL. The backend has
   been run locally with Python 3.10 and the frontend with Node.js 22.
2. From the repository root, start the development Redis instance:

   ```powershell
   docker compose up -d redis
   ```

3. Create `backend\.env` with the required database, Redis, authentication,
   OpenAI, Resend, and trusted-origin settings. Never commit secrets. Set up
   the database schema and applicable migrations as described in
   [backend setup](backend/README.md).
4. From `backend`, create a virtual environment and install dependencies:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe app\ai\rag\ingest.py
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --loop app.loop:new_event_loop --reload
   ```

   Ingestion **rebuilds the whole local Chroma collection**. Stop the backend
   first when rebuilding an existing index.
5. In another terminal, run the frontend:

   ```powershell
   cd frontend
   npm ci
   npm run dev
   ```

See [frontend setup](frontend/README.md) for API and cookie configuration.
Secure cookies and CSRF protection require a compatible HTTPS setup for
browser testing.

## Testing

From `backend`, run `.\.venv\Scripts\python.exe -m unittest discover -s tests`
with local Redis running. From `frontend`, run `npm run build`. GitHub Actions
runs both checks on pushes and pull requests using an isolated Redis service.
Retrieval and optional paid live-agent evaluations are documented in the
[backend README](backend/README.md#agent-evaluations).

## Deployment status

The repository includes a Render blueprint that builds the Chroma index during
each backend build. Review the LinkedIn PDF and all indexed content before
deploying: the PDF is tracked in Git, indexed, and also supplied to the agent
as context. Build-time indexing makes the collection part of the deployed
artifact; verify it after deployment and restart. The deployment, provider
spending controls, staging tests, and visitor-data retention policy are not
yet verified or configured by this repository.

For Render, Vercel, secrets, proxy limitations, monitoring, and staging checks,
see [deployment guidance](backend/README.md#deployment-checklist).

## AI-assisted development

I developed this personal project with assistance from GitHub Copilot, Claude,
and Grok. I used AI tools to explore design choices, write and review code,
develop evaluations, and refine prompts. I remain responsible for reviewing
the results, testing behavior, and deciding what to deploy.
