from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.ext.asyncio import AsyncSession
from app.emails.sendemail import send_email
import os


class NotifyOwnerInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    recruiter_name: str = Field(min_length=1, max_length=255)
    job_title: str = Field(min_length=1, max_length=255)
    job_description: str = Field(min_length=1, max_length=2000)
    recruiter_email: str | None = Field(default=None, min_length=1, max_length=255)
    recruiter_phone: str | None = Field(default=None, min_length=1, max_length=50)
    recruiter_company: str | None = Field(default=None, min_length=1, max_length=255)
    conversation_id: int

    @model_validator(mode="after")
    def require_contact(self):
        if not self.recruiter_email and not self.recruiter_phone:
            raise ValueError("Provide a recruiter email or phone number")
        if not self.conversation_id:
            raise ValueError("Provide a conversation ID")
        if not self.job_title and not self.job_description:
            raise ValueError("Provide a job title and description")
        
        return self


async def notify_owner(
    db: AsyncSession,
    conversation_id: int,
    request: NotifyOwnerInput,
) -> dict:
    
    my_email = os.getenv("MY_EMAIL")
    if not my_email:
        raise ValueError("MY_EMAIL environment variable is not set")
    
    body = (
    f"Recruiter: {request.recruiter_name}\n"
    f"Job title: {request.job_title}\n"
    f"Job description: {request.job_description}\n"
    f"Email: {request.recruiter_email or 'Not provided'}\n"
    f"Phone: {request.recruiter_phone or 'Not provided'}\n"
    f"Company: {request.recruiter_company or 'Not provided'}\n"
    f"Conversation ID: {request.conversation_id}\n"
    )
    
    

    await send_email(
        recipient=my_email,
        subject= f"A recruiter wants to talk to you (Conversation ID: {request.conversation_id})",
        body=body,
    )

    return {"sent": True}
  

NOTIFY_OWNER_TOOL = {
    "type": "function",
    "function": {
        "name": "notify_owner",
        "description": (
            "Notify the owner when a visitor explicitly wants an interview "
            "or conversation and agrees to have their details saved and shared. "
            "Include only details the visitor actually provided. Ask for the "
            "recruiter's name, job title, job description, and at least one "
            "contact method before calling. The server requires the visitor's "
            "single explicit consent for saving and sharing."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "recruiter_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                },
                "job_title": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                },
                "job_description": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 2000,
                },
                "recruiter_email": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                },
                "recruiter_phone": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                },
                "recruiter_company": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                },
            },
            "required": ["recruiter_name", "job_title", "job_description"],
            "additionalProperties": False,
        },
    },
}