import os
from dotenv import load_dotenv
from pwdlib import PasswordHash
from fastapi.security import OAuth2PasswordBearer
import secrets

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 120))

if not SECRET_KEY or len(SECRET_KEY.encode()) < 32:
    raise RuntimeError("SECRET_KEY must be at least 32 bytes")
if ALGORITHM != "HS256":
    raise RuntimeError("ALGORITHM must be HS256")
if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")
  

password_hasher = PasswordHash.recommended()
oauth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/token")

def generate_email_verification_token() -> str:
    return secrets.token_urlsafe(32)

def generate_2fa_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"