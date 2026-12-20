from pydantic import BaseModel, Field, field_validator


def validate_new_password(value: str) -> str:
    if (
        not 8 <= len(value) <= 128
        or not any(c.islower() for c in value)
        or not any(c.isupper() for c in value)
        or not any(c.isdigit() for c in value)
        or all(c.isalnum() for c in value)
        or any(c.isspace() for c in value)
    ):
        raise ValueError(
            "Password must be 8-128 characters with an uppercase letter, a lowercase letter, "
            "a number and a special character, and no spaces"
        )
    return value


class RegisterRequest(BaseModel):
    email: str
    full_name: str
    password: str
    company: str | None = Field(default=None, max_length=255)
    job_title: str | None = Field(default=None, max_length=255)
    hiring_for: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=255)

    _validate_password = field_validator("password")(validate_new_password)
    

class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=1, max_length=256)

    
class LoginRequest(BaseModel):
    email: str
    password: str


class Verify2FARequest(BaseModel):
    challenge: str = Field(min_length=1, max_length=128)
    code: str = Field(pattern=r"^[0-9]{6}$")

class Resend2FARequest(BaseModel):
    challenge: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: str
    
class ResendVerificationRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1, max_length=256)
    password: str

    _validate_password = field_validator("password")(validate_new_password)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
