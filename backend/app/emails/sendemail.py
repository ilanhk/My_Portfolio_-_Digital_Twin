import os
from pathlib import Path

import resend
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
resend.api_key = os.environ["RESEND_API_KEY"]
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")





async def send_email(recipient: str, subject: str, body: str) -> str:
    params: resend.Emails.SendParams = {
        "from": "Ilan Lieberman Digital Twin <noreply@mail.ilanliebermanportfolio.com>",
        "to": [recipient],
        "subject": subject,
        "text": body,
    }
    result = await resend.Emails.send_async(params)
    return result["id"]



# Send Email Verification Email
async def send_email_verification_email(recipient: str, token: str) -> str:
    subject = "Ilan Lieberman Digital Twin - Email Verification"
    body = f"Click the link to verify your email: {FRONTEND_URL}/email-verified?token={token}"
    return await send_email(recipient, subject, body)

# Send 2FA Email
async def send_2fa_email(recipient: str, code: str) -> str:
    subject = "Ilan Lieberman Digital Twin - Your 2FA Code"
    body = f"Your 2FA code is: {code}"
    return await send_email(recipient, subject, body)

# Send Password Reset Email
async def send_password_reset_email(recipient: str, token: str) -> str:
    subject = "Ilan Lieberman Digital Twin - Password Reset Request"
    body = f"Click the link to reset your password: {FRONTEND_URL}/reset-password?token={token}"
    return await send_email(recipient, subject, body)

