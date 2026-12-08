import re

from pydantic import BaseModel, ConfigDict, Field

from app.ai import config


class AvailabilityOrContactInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    job_title: str | None = Field(default=None, min_length=1, max_length=255)


def _normalize_title(value: str) -> str:
    return " ".join(re.sub(r"[\W_]+", " ", value.casefold()).split())


def find_cv(job_title: str) -> tuple[str | None, str | None]:
    title = _normalize_title(job_title)
    matches = [
        url
        for key, url in config.CV_URLS.items()
        if (normalized_key := _normalize_title(key))
        and re.search(rf"(?<!\w){re.escape(normalized_key)}(?!\w)", title)
    ]
    if len(matches) > 1:
        return None, "Multiple CV categories match; ask the visitor to clarify the role."
    if len(matches) == 1 and matches[0] and matches[0].strip():
        return matches[0], None
    return None, (
        "No matching CV is available. Offer the public contact details if available, "
        "or offer to notify the owner with the visitor's consent."
    )


async def get_availability_or_contact(request: AvailabilityOrContactInput) -> dict:
    result = {
        "email": config.PUBLIC_EMAIL,
        "linkedin_url": config.PUBLIC_LINKEDIN_URL,
        "cv_url": config.PUBLIC_CV_URL,
        "location": config.PUBLIC_LOCATION,
        "open_to_work": config.OPEN_TO_WORK,
    }
    if request.job_title is not None:
        result["cv_url"], result["cv_message"] = find_cv(request.job_title)
    return result


GET_AVAILABILITY_OR_CONTACT_TOOL = {
    "type": "function",
    "function": {
        "name": "get_availability_or_contact",
        "description": (
            "Get the owner's current public contact details, location, and "
            "whether they are open to work. Use this for those questions "
            "instead of relying on other potentially outdated sources. "
            "When a visitor asks for a role-specific CV, provide their job title. "
            "If the CV is unavailable or the match is ambiguous, follow cv_message. "
            "A CV match does not establish qualifications. "
            "A null value means the information is unavailable; do not guess it."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "job_title": {
                    "type": "string",
                    "description": "The visitor's job title when requesting a role-specific CV.",
                    "minLength": 1,
                    "maxLength": 255,
                },
            },
            "additionalProperties": False,
        },
    },
}
