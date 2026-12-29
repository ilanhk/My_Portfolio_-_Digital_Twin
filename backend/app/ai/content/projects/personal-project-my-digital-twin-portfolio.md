---
type: project
title: AI digital twin portfolio
status: in progress
repo: https://github.com/ilanhk/My_Portfolio_-_Digital_Twin
themes: [AI agents, retrieval augmented generation, full stack development, evaluation, learning]
skills: [python, fastapi, openai sdk, chromadb, postgresql, redis, react, redux, typescript]
---
# AI digital twin portfolio

Questions this answers: Have you built a feature with an LLM API or SDK?
Have you built an AI agent? How do you use RAG? How do you evaluate an
agent? How do you use AI coding tools? What have you built with Python,
FastAPI, React, and PostgreSQL?

**Status:** This is a personal project, not paid professional experience.
It is in progress. The application and agent are implemented; deployment to
Render and use of Cloudflare R2 for project images are planned, not claims
of a completed production deployment.

**The idea:** I built a portfolio with an AI digital twin to help recruiters
explore my experience and projects. This is my first project creating and
adding an AI agent to an application.

**Stack and decisions:** The backend uses Python, FastAPI, PostgreSQL,
Chroma, and the OpenAI SDK; the frontend uses React and Redux Toolkit. I
chose FastAPI as an opportunity to learn a Python web framework, and
PostgreSQL because the application has relational data and benefits from
transactions. The application uses an HttpOnly, Secure, SameSite cookie for
authentication and an email login code instead of an SMS code. 

**Frontend organization:** I organized features such as users, visitors, and
projects into separate folders. Many components keep their CSS modules beside
the component, separating styling from logic and making the code easier to
navigate. Redux Toolkit manages feature state in slices, and components use
selectors to read the values they need. Some selectors use `createSelector`
to memoize their results. When a selected value stays the same, `useSelector`
avoids a re-render caused by that store update.

**My AI work:** I built the application with help from GitHub Copilot, Claude,
and Grok. I integrated the OpenAI SDK into the backend, using AI coding tools
to assist with development and testing. The backend calls an LLM through the
SDK and uses a tool-calling loop to run application functions and return
their results to the model. The agent searches portfolio material in Chroma
using retrieval augmented generation (RAG). Other tools can record unanswered
questions and, with the appropriate consent, support recruiter follow-up.
This is direct tool calling, not an MCP integration.

**Request flow:** A visitor submits a question in the React chat, and Redux
sends it to the FastAPI chat endpoint. The backend checks the limits, uses
PostgreSQL for conversation history, and passes the question and history to
the agent. When the model calls the portfolio search tool, the backend
retrieves relevant material from Chroma and returns it to the model. The
backend saves the answer in PostgreSQL and sends it back to the frontend.

**Challenges and evaluation:** Learning FastAPI, agent tools, prompts, and
RAG was new to me, as was deciding how to organize the backend to integrate
the AI agent. Adding information to the RAG knowledge base and testing
responses also took time. A particular challenge is reducing unsupported
answers without making the agent too reluctant to answer. I used retrieved
portfolio evidence, instructions to acknowledge uncertainty, and an
unknown-question tool to identify gaps. The project includes retrieval and
agent evaluation cases for expected sources, supported facts, unsupported
questions, and prompt-injection attempts. With GitHub Copilot's help, I
explored design choices, created test cases, reviewed the results, and
improved the system prompt. The evaluation checks have limitations and do
not guarantee accurate answers.

**Evaluation finding:** In two recorded retrieval runs on December 27, 2026,
the result changed from 19/21 to 21/21 passing cases after expected-source
paths were corrected and an acceptable source was added to a test. The retrieved
sources did not change between those reports, so this was a correction to the
evaluation, not a measured improvement in retrieval. The result applies to
that small curated test set and does not measure the agent's answer accuracy.

**Cost management and caching:** To help manage AI costs, I added rate limits
for chat requests and title generation, plus per-conversation message limits.
Registered users have a higher conversation limit than guests; the limits
count stored messages, including assistant replies. Redis makes the
rate-limit checks atomic and shared across backend workers. I also created
reusable Redis cache helpers and used them for public project data, which is
expected to change infrequently. I have not cached users, visitors, or
messages, partly because they may contain sensitive information and require
careful authorization and invalidation.

**Visitor experience and next steps:** Visitors can use the chat as guests;
they can also register or provide details with consent for follow-up. Further
work includes improving retrieval and partial answers to complex role-fit
questions, then preparing deployment.
