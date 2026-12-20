from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    company: str | None
    job_title: str | None
    hiring_for: str | None
    notes: str | None
    role: str | None


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    current_password: str | None = None
    company: str | None = Field(default=None, max_length=255)
    job_title: str | None = Field(default=None, max_length=255)
    hiring_for: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=255)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str:
        if value is None or not value.strip():
            raise ValueError("Full name cannot be empty")
        return value.strip()

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Email cannot be empty")
        return value