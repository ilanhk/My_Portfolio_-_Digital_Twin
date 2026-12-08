import os

from dotenv import load_dotenv

load_dotenv(override=True)

# Per-environment values, overridable from .env
MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
DAILY_TOKEN_LIMIT = int(os.getenv("DAILY_TOKEN_LIMIT", "200000"))

# Cost and abuse limits, reviewed like code
MAX_TOOL_ITERATIONS = 5
MAX_COMPLETION_TOKENS = 800
MAX_HISTORY_MESSAGES = 20
MAX_MESSAGE_CHARS = 2000

# These values are public: the agent may share them with any visitor.
PUBLIC_EMAIL: str | None = os.getenv("PUBLIC_EMAIL")
PUBLIC_LINKEDIN_URL: str | None = os.getenv("PUBLIC_LINKEDIN_URL")
PUBLIC_CV_URL: str | None = os.getenv("PUBLIC_CV_URL")
PUBLIC_LOCATION: str | None = os.getenv("PUBLIC_LOCATION")
OPEN_TO_WORK: bool | None = os.getenv("OPEN_TO_WORK", "True").lower() in ("true", "1", "yes")

CV_URLS = {
  "full stack": os.getenv("FULL_STACK_CV"),
  "backend": os.getenv("BACKEND_CV"),
  "frontend": os.getenv("FRONTEND_CV"),
  "software engineer": os.getenv("SOFTWARE_ENGINEER_CV"),
  "ai engineer": os.getenv("AI_ENGINEER_CV"),
  "support engineer": os.getenv("TECHNICAL_SUPPORT_CV"),
  "sales engineer": os.getenv("SALES_ENGINEER_CV"),
  "solutions engineer": os.getenv("SOLUTIONS_ENGINEER_CV")
}
