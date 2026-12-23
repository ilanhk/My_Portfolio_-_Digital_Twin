from pydantic import BaseModel, ConfigDict, Field


class ProjectCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    summary: str | None = None
    github_url: str | None = Field(default=None, max_length=255)
    deployed_url: str | None = Field(default=None, max_length=255)
    tech_stack: dict[str, list[str]] = Field(default_factory=dict)
    sort_order: int = Field(default=0, ge=0)


class ProjectUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(default=None, min_length=1, max_length=255)
    summary: str | None = None
    github_url: str | None = Field(default=None, max_length=255)
    deployed_url: str | None = Field(default=None, max_length=255)
    tech_stack: dict[str, list[str]] = Field(default_factory=dict)
    sort_order: int = Field(default=0, ge=0)