from fastapi import FastAPI
from app.auth import auth
from app.auth.browser_security import install_browser_security, trusted_origins_from_env
from app.users import users
from app.messages import messages
from app.projects import projects
from app.chat import chat

app = FastAPI(title="My Digital Twin API")

install_browser_security(app, trusted_origins_from_env())

app.include_router(auth.router)
app.include_router(users.router)
# conversations router disabled: stale (expects a Pydantic body) and unauthenticated
app.include_router(messages.router)
app.include_router(projects.router)
app.include_router(chat.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}
