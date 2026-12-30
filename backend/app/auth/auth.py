from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone
import jwt
from app.database import get_db
from app.users.models import User
from resend.exceptions import ResendError
from app.auth.schemas import RegisterRequest, VerifyEmailRequest, LoginRequest, Verify2FARequest, Resend2FARequest, ForgotPasswordRequest, ResendVerificationRequest, ResetPasswordRequest, TokenResponse
from app.users.schemas import UserResponse
from app.auth.utils.security import password_hasher, generate_email_verification_token, generate_2fa_code, SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from app.emails.sendemail import send_email_verification_email, send_password_reset_email, send_2fa_email
from app.auth.dependencies import get_current_user


router = APIRouter(
  prefix="/auth",
  tags=["auth"],
)
logger = logging.getLogger(__name__)


async def deliver_or_rollback(db: AsyncSession, delivery) -> None:
    try:
        await delivery
    except (ResendError, RuntimeError) as error:
        # Transport errors can quote request headers, which contain the API key
        error_type = getattr(error, "error_type", type(error).__name__)
        reason = "" if error_type in ("HttpClientError", "RuntimeError") else str(error)
        logger.error("Email delivery failed (%s) %s", error_type, reason)
        await db.rollback()
        raise HTTPException(status_code=502, detail="Could not send the email. Please try again in a minute.")


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    password_hash = await run_in_threadpool(password_hasher.hash, request.password)
    user = User(
        email=request.email,
        full_name=request.full_name,
        password_hash=password_hash,
        company=request.company,
        job_title=request.job_title,
        hiring_for=request.hiring_for,
        notes=request.notes,
    )
    db.add(user)
    email_verification_token = generate_email_verification_token()
    email_verification_token_hash = hashlib.sha256(email_verification_token.encode()).hexdigest()
    try:
        await db.flush()
        await db.execute(
            text("""
                INSERT INTO verification_tokens (user_id, email, purpose, token_hash, expires_at)
                VALUES (:user_id, :email, 'verify_email', :token_hash, CURRENT_TIMESTAMP + INTERVAL '1 hour')
            """),
            {"user_id": user.id, "email": user.email, "token_hash": email_verification_token_hash},
        )
        await deliver_or_rollback(db, send_email_verification_email(user.email, email_verification_token))
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if (
            getattr(exc.orig, "sqlstate", None) == "23505"
            and getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            == "users_email_key"
        ):
            raise HTTPException(status_code=409, detail="Email already registered") from exc
        raise
    await db.refresh(user)

    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        company=user.company,
        job_title=user.job_title,
        hiring_for=user.hiring_for,
        notes=user.notes,
        role=user.role,
    )



@router.post("/verify-email")
async def verify_email(
    request: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
):
    token_hash = hashlib.sha256(request.token.encode()).hexdigest()

    result = await db.execute(
        text("""
            DELETE FROM verification_tokens
            WHERE token_hash = :token_hash
              AND purpose IN ('verify_email', 'change_email')
              AND expires_at > CURRENT_TIMESTAMP
            RETURNING user_id, email, purpose
        """),
        {"token_hash": token_hash},
    )
    verification = result.first()

    if verification is None:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    if verification.purpose == "change_email":
        try:
            result = await db.execute(
                text("UPDATE users SET email = :email WHERE id = :user_id AND email_verified = true RETURNING id"),
                {"user_id": verification.user_id, "email": verification.email},
            )
        except IntegrityError as exc:
            await db.rollback()
            if getattr(exc.orig, "sqlstate", None) == "23505":
                raise HTTPException(status_code=409, detail="Email already registered") from exc
            raise
    else:
        result = await db.execute(
            text("""
                UPDATE users SET email_verified = true
                WHERE id = :user_id AND email = :email
                RETURNING id
            """),
            {"user_id": verification.user_id, "email": verification.email},
        )
    if result.first() is None:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    await db.commit()
    return {"message": "Email verified"}


@router.post("/resend-verification")
async def resend_verification(request: ResendVerificationRequest, db: AsyncSession = Depends(get_db)):
    message = {"message": "If the account exists and is not verified, a new verification email was sent"}

    result = await db.execute(
        text("SELECT id, email FROM users WHERE email = :email AND NOT email_verified"),
        {"email": request.email},
    )
    user = result.first()
    if user is None:
        return message

    # Tokens last an hour, so one with more than 59 minutes left was created in the last minute
    recent = await db.execute(
        text("""
            SELECT 1 FROM verification_tokens
            WHERE user_id = :user_id AND purpose = 'verify_email'
              AND expires_at > CURRENT_TIMESTAMP + INTERVAL '59 minutes'
        """),
        {"user_id": user.id},
    )
    if recent.first() is not None:
        raise HTTPException(status_code=429, detail="Please wait a minute before requesting another email")

    token = generate_email_verification_token()
    await db.execute(
        text("DELETE FROM verification_tokens WHERE user_id = :user_id AND purpose = 'verify_email'"),
        {"user_id": user.id},
    )
    await db.execute(
        text("""
            INSERT INTO verification_tokens (user_id, email, purpose, token_hash, expires_at)
            VALUES (:user_id, :email, 'verify_email', :token_hash, CURRENT_TIMESTAMP + INTERVAL '1 hour')
        """),
        {"user_id": user.id, "email": user.email, "token_hash": hashlib.sha256(token.encode()).hexdigest()},
    )
    await deliver_or_rollback(db, send_email_verification_email(user.email, token))
    await db.commit()
    return message


# Login
@router.post("/login")
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    email_hash = hmac.new(
        SECRET_KEY.encode(), ("login:" + request.email.lower()).encode(), hashlib.sha256
    ).hexdigest()
    limit = await db.execute(
        text("""
            INSERT INTO login_attempt_limits (email_hash, attempts, expires_at)
            VALUES (:email_hash, 1, CURRENT_TIMESTAMP + INTERVAL '15 minutes')
            ON CONFLICT (email_hash) DO UPDATE SET
                attempts = CASE WHEN login_attempt_limits.expires_at <= CURRENT_TIMESTAMP
                    THEN 1 ELSE login_attempt_limits.attempts + 1 END,
                expires_at = CASE WHEN login_attempt_limits.expires_at <= CURRENT_TIMESTAMP
                    THEN CURRENT_TIMESTAMP + INTERVAL '15 minutes'
                    ELSE login_attempt_limits.expires_at END
            RETURNING attempts
        """),
        {"email_hash": email_hash},
    )
    attempts = limit.scalar_one()
    await db.commit()
    if attempts > 5:
        raise HTTPException(status_code=429, detail="Too many login attempts")

    result = await db.execute(
        text("""
            SELECT id, email, password_hash, email_verified
            FROM users
            WHERE email = :email
        """),
        {"email": request.email},
    )
    user = result.first()

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    password_valid = await run_in_threadpool(
        password_hasher.verify, request.password, user.password_hash
    )
    if not password_valid:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Email not verified")

    challenge = secrets.token_urlsafe(32)
    challenge_hash = hashlib.sha256(challenge.encode()).hexdigest()
    code = generate_2fa_code()
    code_hash = hmac.new(
        SECRET_KEY.encode(), f"2fa:{challenge}:{code}".encode(), hashlib.sha256
    ).hexdigest()
    await db.execute(
        text("""
            INSERT INTO login_challenges
                (challenge_hash, user_id, email, code_hash, expires_at)
            VALUES (:challenge_hash, :user_id, :email, :code_hash,
                    CURRENT_TIMESTAMP + INTERVAL '10 minutes')
        """),
        {"challenge_hash": challenge_hash, "user_id": user.id, "email": user.email, "code_hash": code_hash},
    )
    await deliver_or_rollback(db, send_2fa_email(user.email, code))
    await db.commit()

    return {"message": "2FA code sent", "challenge": challenge}


@router.post("/resend-2fa")
async def resend_2fa(request: Resend2FARequest, db: AsyncSession = Depends(get_db)):
    challenge_hash = hashlib.sha256(request.challenge.encode()).hexdigest()
    result = await db.execute(
        text("""
            SELECT email FROM login_challenges
            WHERE challenge_hash = :challenge_hash
              AND expires_at > CURRENT_TIMESTAMP AND consumed_at IS NULL AND attempts < 5
        """),
        {"challenge_hash": challenge_hash},
    )
    challenge = result.first()
    if challenge is None:
        raise HTTPException(status_code=400, detail="Login challenge expired. Please log in again.")

    email_hash = hmac.new(
        SECRET_KEY.encode(), ("resend-2fa:" + challenge.email.lower()).encode(), hashlib.sha256
    ).hexdigest()
    limit = await db.execute(
        text("""
            INSERT INTO login_attempt_limits (email_hash, attempts, expires_at)
            VALUES (:email_hash, 1, CURRENT_TIMESTAMP + INTERVAL '1 minute')
            ON CONFLICT (email_hash) DO UPDATE SET
                attempts = 1, expires_at = CURRENT_TIMESTAMP + INTERVAL '1 minute'
            WHERE login_attempt_limits.expires_at <= CURRENT_TIMESTAMP
            RETURNING email_hash
        """),
        {"email_hash": email_hash},
    )
    allowed = limit.first() is not None
    await db.commit()
    if not allowed:
        raise HTTPException(status_code=429, detail="Please wait a minute before resending the code.")

    code = generate_2fa_code()
    code_hash = hmac.new(
        SECRET_KEY.encode(), f"2fa:{request.challenge}:{code}".encode(), hashlib.sha256
    ).hexdigest()
    result = await db.execute(
        text("""
            UPDATE login_challenges
            SET code_hash = :code_hash
            WHERE challenge_hash = :challenge_hash
              AND expires_at > CURRENT_TIMESTAMP AND consumed_at IS NULL AND attempts < 5
              AND EXISTS (
                  SELECT 1 FROM users
                  WHERE users.id = login_challenges.user_id
                    AND users.email = login_challenges.email AND users.email_verified = true
              )
            RETURNING email
        """),
        {"challenge_hash": challenge_hash, "code_hash": code_hash},
    )
    challenge = result.first()
    if challenge is None:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Login challenge expired. Please log in again.")
    await deliver_or_rollback(db, send_2fa_email(challenge.email, code))
    await db.commit()
    return {"message": "A new code has been sent to your email."}


# verify 2FA code from email
@router.post("/verify-2fa")
async def verify_2fa(request: Verify2FARequest, response: Response, db: AsyncSession = Depends(get_db)):
    challenge_hash = hashlib.sha256(request.challenge.encode()).hexdigest()
    code_hash = hmac.new(
        SECRET_KEY.encode(), f"2fa:{request.challenge}:{request.code}".encode(), hashlib.sha256
    ).hexdigest()
    result = await db.execute(
        text("""
            UPDATE login_challenges
            SET attempts = attempts + 1,
                consumed_at = CASE WHEN code_hash = :code_hash
                    THEN CURRENT_TIMESTAMP ELSE consumed_at END
            WHERE challenge_hash = :challenge_hash
              AND expires_at > CURRENT_TIMESTAMP
              AND consumed_at IS NULL
              AND attempts < 5
            RETURNING user_id, email, code_hash = :code_hash AS verified
        """),
        {"challenge_hash": challenge_hash, "code_hash": code_hash},
    )
    verification = result.first()
    if verification is None or not verification.verified:
        await db.commit()
        raise HTTPException(status_code=400, detail="Invalid or expired 2FA code")
    result = await db.execute(
        text("""
            SELECT id FROM users
            WHERE id = :user_id AND email = :email AND email_verified = true
        """),
        {"user_id": verification.user_id, "email": verification.email},
    )
    if result.first() is None:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Invalid or expired 2FA code")

    expiry = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    token = jwt.encode({"sub": str(verification.user_id), "exp": expiry}, SECRET_KEY, algorithm="HS256")
    await db.commit()
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    return {"message": "Login successful"}


# Logout
@router.post("/logout", dependencies=[Depends(get_current_user)])
async def logout(response: Response):
    response.delete_cookie("access_token", path="/", secure=True, httponly=True, samesite="strict")
    return {"message": "Logged out"}

# forgot password
@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("""
            SELECT id, email
            FROM users
            WHERE email = :email
        """),
        {"email": request.email},
    )
    user = result.first()

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    reset_token = generate_email_verification_token()
    reset_token_hash = hashlib.sha256(reset_token.encode()).hexdigest()
    await db.execute(
        text("""
            INSERT INTO verification_tokens (user_id, email, purpose, token_hash, expires_at)
            VALUES (:user_id, :email, 'reset_password', :token_hash, CURRENT_TIMESTAMP + INTERVAL '1 hour')
        """),
        {"user_id": user.id, "email": user.email, "token_hash": reset_token_hash},
    )
    await deliver_or_rollback(db, send_password_reset_email(user.email, reset_token))
    await db.commit()

    return {"message": "Password reset email sent"}


@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    token_hash = hashlib.sha256(request.token.encode()).hexdigest()
    password_hash = await run_in_threadpool(password_hasher.hash, request.password)

    result = await db.execute(
        text("""
            DELETE FROM verification_tokens
            WHERE token_hash = :token_hash
              AND purpose = 'reset_password'
              AND expires_at > CURRENT_TIMESTAMP
            RETURNING user_id, email
        """),
        {"token_hash": token_hash},
    )
    reset = result.first()
    if reset is None:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    result = await db.execute(
        text("""
            UPDATE users SET password_hash = :password_hash
            WHERE id = :user_id AND email = :email
            RETURNING id
        """),
        {"password_hash": password_hash, "user_id": reset.user_id, "email": reset.email},
    )
    if result.first() is None:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    await db.commit()
    return {"message": "Password reset"}