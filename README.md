# AI Digital Twin Portfolio

A full-stack portfolio with an AI assistant that helps recruiters explore my
experience, skills, and projects. It combines a React frontend with a FastAPI
backend, retrieval-augmented generation (RAG), and an OpenAI tool-calling
agent.

**[Live demo](https://my-portfolio-digital-twin.vercel.app/)** |
**[Backend setup and technical details](backend/README.md)** |
**[Agent evaluations](backend/README.md#agent-evaluations)**

Try asking:

- "Summarize Ilan's experience in 30 seconds."
- "What challenges did Ilan encounter building this portfolio?"
- "How does the digital twin use RAG?"

Guest chat is available without an account. The backend runs on a free Render
instance, so the first request after inactivity may take a minute. Registration
emails currently use Resend's test sender and are limited to the Resend
account owner's address.

## What this project demonstrates

- **A grounded AI assistant:** the agent searches indexed portfolio material
  before answering career and project questions, and is instructed to
  acknowledge gaps rather than invent details.
- **Tool calling in a real application:** the backend executes model-requested
  tools for portfolio search, unknown questions, and consent-based recruiter
  follow-up.
- **Full-stack ownership:** a responsive React interface, FastAPI endpoints,
  relational data, authentication, and an owner dashboard for managing
  portfolio content and reviewing conversations.
- **Operational considerations:** Redis-backed rate limits and project caching,
  structured chat logs, a readiness endpoint, and an automated CI workflow.
- **Evaluation and iteration:** curated retrieval and agent cases cover
  relevant sources, unsupported questions, privacy, consent, and
  prompt-injection attempts.

This is a personal project, built with assistance from GitHub Copilot, Claude,
and Grok. I used these tools to explore design choices, develop and review
code, create evaluations, and refine prompts; I remain responsible for
reviewing the results and testing behavior.

## Screenshots

These screenshots were captured locally without a backend connection.

![Portfolio introduction](docs/screenshots/portfolio.png)
![Chat interface](docs/screenshots/chat.png)

## How it works

```mermaid
flowchart LR
    Visitor --> React[React + Redux]
    React -->|same-origin API proxy| FastAPI
    FastAPI -->|conversations and projects| PostgreSQL
    FastAPI -->|rate limits and project cache| Redis
    FastAPI <-->|model requests and tool results| OpenAI
    FastAPI -->|portfolio search| Chroma
    Sources[Portfolio files and LinkedIn PDF] -->|indexing| Chroma
```

1. A visitor sends a message from the React chat interface.
2. FastAPI checks the applicable limits and loads conversation history.
3. The model can request tools; the backend executes them and sends the results
   back to the model. Portfolio search retrieves relevant material from Chroma.
4. The backend stores the conversation in PostgreSQL and returns the reply.
   The agent is instructed to record unanswered questions about the portfolio
   owner so gaps in the knowledge base can be reviewed.

The model decides when to call tools, so recording unknown questions and
answering accurately are not guaranteed. Important details should be
confirmed directly with me.

## Tech stack

| Area | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Redux Toolkit, Vite, Material UI, CSS Modules |
| Backend | Python, FastAPI, SQLAlchemy |
| AI and retrieval | OpenAI SDK, tool calling, Chroma |
| Data and caching | PostgreSQL, Redis |
| Deployment and CI | Vercel, Render, Neon, Cloudflare R2, GitHub Actions |

The frontend is hosted on Vercel and proxies `/api` requests to the Render
backend. PostgreSQL is hosted on Neon; Redis supports rate limiting and
caching. The Render build rebuilds the Chroma index from the repository's
portfolio content.

## Engineering decisions

- **Retrieval over unsupported claims:** portfolio sources give the agent
  context for career and project answers; an unknown-question tool helps
  identify missing information.
- **Privacy and access:** guest chat is available without registration.
  Registered users can access their own chat history; owner-only endpoints
  protect administration. Browser writes use CSRF and trusted-origin checks.
- **Cost and reliability:** Redis shares rolling rate limits across workers,
  and public project data is cached. Chat returns an error if Redis is
  unavailable rather than bypassing limits.
- **Evaluation with caveats:** retrieval checks measure expected sources and
  rejection of unsupported queries; optional live-agent checks exercise tool
  choices and answer content. These are small, curated tests, not guarantees
  of accuracy or security.

## Run locally

The project has been run locally with Python 3.10 and Node.js 22. Install
Python, Node.js, Docker Desktop, and PostgreSQL, then:

1. Start Redis from the repository root:

   ```powershell
   docker compose up -d redis
   ```

2. Create `backend\.env` with the database, Redis, authentication, OpenAI,
   Resend, and trusted-origin settings. Never commit secrets. Set up a new
   database as described in the [backend setup](backend/README.md).

3. From the `backend` directory, install dependencies, build the local
   retrieval index, and start the API:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe app\ai\rag\ingest.py
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --loop app.loop:new_event_loop --reload
   ```

   Ingestion **rebuilds the whole local Chroma collection**. Stop the backend
   first when rebuilding an existing index.

4. In another terminal, start the frontend:

   ```powershell
   cd frontend
   npm ci
   npm run dev
   ```

See the [backend README](backend/README.md) for environment variables,
migrations, and deployment guidance, and the [frontend README](frontend/README.md)
for API and cookie configuration. Secure cookies and CSRF protection require
a compatible HTTPS setup for browser testing.

## Tests and evaluation

With local Redis running, execute the backend tests from `backend`:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Build the frontend from `frontend`:

```powershell
npm run build
```

GitHub Actions runs these checks on pushes and pull requests with an isolated
Redis service. The [evaluation guide](backend/README.md#agent-evaluations)
explains how to run retrieval checks and optional paid live-agent evaluations,
and how to interpret their results.

## Current limitations

- The assistant can produce incorrect or incomplete answers; tool use and
  privacy instructions are not guarantees.
- A verified Resend sender domain is needed before registration and login
  emails can be sent to arbitrary visitors.
- Chat and visitor records are retained until deletion is requested; there is
  no automatic retention schedule. See the [deletion guidance](backend/README.md#deployment-checklist).
- The daily token check is not a hard spending cap. Trusted-proxy handling,
  monitoring, and deployment checks need to be verified for the environment.
- The LinkedIn PDF is tracked, indexed, and supplied as agent context. Review
  it and other indexed material before publishing changes.
