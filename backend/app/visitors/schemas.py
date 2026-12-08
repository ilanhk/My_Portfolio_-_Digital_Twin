from pydantic import BaseModel, ConfigDict, Field, field_validator

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class VisitorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    phone_number: str | None = Field(default=None, max_length=20)
    company: str | None = Field(default=None, max_length=255)
    job_title: str | None = Field(default=None, max_length=255)
    hiring_for: str | None = Field(default=None, max_length=500)
    job_description: str | None = None
    notes: str | None = Field(default=None, max_length=255)

class VisitorUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=255)
    phone_number: str | None = Field(default=None, max_length=20)
    company: str | None = Field(default=None, max_length=255)
    job_title: str | None = Field(default=None, max_length=255)
    hiring_for: str | None = Field(default=None, max_length=500)
    job_description: str | None = None
    notes: str | None = Field(default=None, max_length=255)

    @field_validator("full_name", "email")
    @classmethod
    def require_non_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Field cannot be null")
        return value