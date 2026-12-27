---
type: project
title: AI digital twin portfolio
status: in progress
repo: https://github.com/ilanhk/My_Portfolio_-_Digital_Twin
themes: [AI agents, retrieval augmented generation, full stack development, evaluation, learning]
skills: [python, fastapi, openai sdk, chromadb, postgresql, react, redux, typescript]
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

**My AI work:** I built the application with help from GitHub Copilot, Claude,
and Grok. I integrated the OpenAI SDK into the backend, using AI coding tools
to assist with development and testing. The backend calls an LLM through the
SDK and uses a tool-calling loop to run application functions and return
their results to the model. The agent searches portfolio material in Chroma
using retrieval augmented generation (RAG). Other tools can record unanswered
questions and, with the appropriate consent, support recruiter follow-up.
This is direct tool calling, not an MCP integration.

**Challenges and evaluation:** Learning FastAPI, agent tools, prompts, and
RAG was new to me. A particular challenge is reducing unsupported answers
without making the agent too reluctant to answer. I used retrieved portfolio
evidence, instructions to acknowledge uncertainty, and an unknown-question
tool to identify gaps. The project includes retrieval and agent evaluation
cases for expected sources, supported facts, unsupported questions, and
prompt-injection attempts. With GitHub Copilot's help I created test cases,
reviewed the results, and used them to improve the system prompt. The
evaluation checks have limitations and do not guarantee accurate answers.

**Visitor experience and next steps:** Visitors can use the chat as guests;
they can also register or provide details with consent for follow-up. Chat
limits help manage API costs. Further work includes improving retrieval and
partial answers to complex role-fit questions, then preparing deployment.
