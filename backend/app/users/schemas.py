from pydantic import BaseModel, ConfigDict, Field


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

    company: str | None = Field(default=None, max_length=255)
    job_title: str | None = Field(default=None, max_length=255)
    hiring_for: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=255)