import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from db import Session, User
from verification_email import send_verification_email

router = APIRouter(prefix="/auth", tags=["accounts"])
bearer = HTTPBearer(auto_error=False)
secret = os.environ.get("DEMO_STORE_JWT_SECRET") or secrets.token_hex(32)
session_seconds = 8 * 60 * 60
pending_seconds = 30 * 60
code_minutes = 10
code_lifetime = timedelta(minutes=code_minutes)
resend_interval = timedelta(minutes=1)
attempt_limit = 5


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Registration(Credentials):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    password: str = Field(min_length=12, max_length=128)


class Verification(BaseModel):
    code: str = Field(pattern=r"^[0-9]{6}$")


def derive_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 1024 * 1024)


def issue_token(user: User, audience: str, lifetime: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(seconds=lifetime)
    return jwt.encode({"sub": str(user.id), "exp": expires, "iss": "demostore", "aud": audience},
                      secret, algorithm="HS256")


def session_for(user: User):
    return {"access_token": issue_token(user, "store", session_seconds), "expires_in": session_seconds}


def pending_session(user: User):
    return {"verification_token": issue_token(user, "verify-email", pending_seconds),
            "expires_in": pending_seconds}


def token_user_id(credentials: HTTPAuthorizationCredentials | None, audience: str) -> int:
    unauthorized = HTTPException(401, "Sign in required.", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    try:
        claims = jwt.decode(credentials.credentials, secret, algorithms=["HS256"],
                            issuer="demostore", audience=audience,
                            options={"require": ["exp", "sub", "iss", "aud"]})
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized


def pending_user_id(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> int:
    return token_user_id(credentials, "verify-email")


def code_digest(user_id: int, code: str) -> str:
    return hmac.digest(secret.encode(), f"verify-email:{user_id}:{code}".encode(), "sha256").hex()


def issue_verification_code(user: User) -> None:
    code = f"{secrets.randbelow(1_000_000):06d}"
    send_verification_email(user.email, code, code_minutes)
    user.verification_digest = code_digest(user.id, code)
    user.verification_expires_at = datetime.now(timezone.utc) + code_lifetime
    user.verification_attempts = 0


@router.post("/register", status_code=201)
def register(data: Registration):
    salt = secrets.token_bytes(16)
    password_hash = salt.hex() + ":" + derive_password(data.password, salt).hex()
    with Session.begin() as db:
        user = User(name=data.name, email=data.email.casefold(), password_hash=password_hash)
        db.add(user)
        try:
            db.flush()
        except IntegrityError:
            raise HTTPException(409, "An account already exists for this email.")
        issue_verification_code(user)
        return pending_session(user)


@router.post("/login")
def login(data: Credentials):
    with Session.begin() as db:
        user = db.scalar(select(User).where(User.email == data.email.casefold()).with_for_update())
        salt, expected = user.password_hash.split(":") if user else ("00" * 16, "00" * 64)
        candidate = derive_password(data.password, bytes.fromhex(salt)).hex()
        if not hmac.compare_digest(candidate, expected) or user is None:
            raise HTTPException(401, "Email or password is incorrect.")
        if user.email_verified_at is None:
            if user.verification_expires_at is None or user.verification_expires_at <= datetime.now(timezone.utc):
                issue_verification_code(user)
            return pending_session(user)
        return session_for(user)


@router.post("/verify-email")
def verify_email(data: Verification, user_id: Annotated[int, Depends(pending_user_id)]):
    with Session() as db:
        user = db.get(User, user_id, with_for_update=True)
        if user is None or user.email_verified_at is not None:
            raise HTTPException(401, "Sign in to continue.")
        now = datetime.now(timezone.utc)
        if (user.verification_expires_at is None or user.verification_expires_at <= now
                or user.verification_attempts >= attempt_limit):
            raise HTTPException(410, "Request a new verification code.")
        if not hmac.compare_digest(code_digest(user.id, data.code), user.verification_digest or ""):
            user.verification_attempts += 1
            db.commit()
            raise HTTPException(400, "That verification code is incorrect.")
        user.email_verified_at = now
        user.verification_digest = None
        user.verification_expires_at = None
        user.verification_attempts = 0
        session = session_for(user)
        db.commit()
        return session


@router.post("/resend-verification", status_code=204)
def resend(user_id: Annotated[int, Depends(pending_user_id)]):
    with Session.begin() as db:
        user = db.get(User, user_id, with_for_update=True)
        if user is None or user.email_verified_at is not None:
            raise HTTPException(401, "Sign in to continue.")
        if (user.verification_expires_at is not None and
                user.verification_expires_at - code_lifetime + resend_interval > datetime.now(timezone.utc)):
            raise HTTPException(429, "Wait one minute before requesting another code.")
        issue_verification_code(user)


@router.get("/me")
def me(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    user_id = token_user_id(credentials, "store")
    with Session() as db:
        user = db.get(User, user_id)
        if user is None or user.email_verified_at is None:
            raise HTTPException(401, "Sign in required.", headers={"WWW-Authenticate": "Bearer"})
        return {"name": user.name, "email": user.email}
