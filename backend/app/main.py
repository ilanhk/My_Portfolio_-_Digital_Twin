import logging

from fastapi import FastAPI
from app.auth import auth
from app.auth.browser_security import install_browser_security, trusted_origins_from_env
from app.users import users
from app.messages import messages
from app.projects import projects
from app.chat import chat
from app.conversations import conversations
from app.visitors import visitors
from app.unknown_questions import unknown_questions

app = FastAPI(title="My Digital Twin API")

# Uvicorn does not configure application loggers, so INFO lines would be dropped
logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s %(message)s")
logging.getLogger("app").setLevel(logging.INFO)

install_browser_security(app, trusted_origins_from_env())

app.include_router(auth.router)
app.include_router(users.router)
# conversations router disabled: stale (expects a Pydantic body) and unauthenticated
app.include_router(messages.router)
app.include_router(projects.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(visitors.router)
app.include_router(unknown_questions.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}
