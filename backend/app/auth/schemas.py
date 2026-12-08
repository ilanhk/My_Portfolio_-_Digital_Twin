from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str
    full_name: str
    password: str
    company: str | None = Field(default=None, max_length=255)
    job_title: str | None = Field(default=None, max_length=255)
    hiring_for: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=255)
    

class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=1, max_length=256)

    
class LoginRequest(BaseModel):
    email: str
    password: str


class Verify2FARequest(BaseModel):
    challenge: str = Field(min_length=1, max_length=128)
    code: str = Field(pattern=r"^[0-9]{6}$")


class ForgotPasswordRequest(BaseModel):
    email: str
    
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
