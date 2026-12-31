import hashlib
import logging
import os
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import jwt
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, EmailStr, Field
from pwdlib import PasswordHash
from sqlalchemy import Boolean, DateTime, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/auth", tags=["authentication"])
password_hash = PasswordHash.recommended()
def normalize_database_url(value: str) -> str:
    value = value.strip()
    if value.startswith("postgres://"):
        return "postgresql+psycopg://" + value[len("postgres://"):]
    if value.startswith("postgresql://"):
        return "postgresql+psycopg://" + value[len("postgresql://"):]
    return value

DATABASE_URL = normalize_database_url(os.getenv("DATABASE_URL", ""))
JWT_SECRET = os.getenv("OQYVA_AUTH_SECRET", "")
JWT_ISSUER = "oqyva-core"
ACCESS_MINUTES = 30
TOKEN_HOURS = 24

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "oqyva_users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    display_name: Mapped[str] = mapped_column(String(80), default="")
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class AuthToken(Base):
    __tablename__ = "oqyva_auth_tokens"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    purpose: Mapped[str] = mapped_column(String(24), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

engine = create_engine(DATABASE_URL, pool_pre_ping=True) if DATABASE_URL else None
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False) if engine else None

def db_session():
    if SessionLocal is None:
        raise HTTPException(status_code=503, detail="Account service is not configured yet.")
    with SessionLocal() as session:
        yield session

def require_config():
    if not DATABASE_URL or not JWT_SECRET:
        raise HTTPException(status_code=503, detail="Account service is not configured yet.")

def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def new_token() -> str:
    return secrets.token_urlsafe(36)

def access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": user.id, "email": user.email, "iss": JWT_ISSUER,
         "iat": now, "exp": now + timedelta(minutes=ACCESS_MINUTES)},
        JWT_SECRET, algorithm="HS256"
    )

def send_email(to_email: str, subject: str, body: str):
    host = os.getenv("SMTP_HOST")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM")
    if not all([host, username, password, sender]):
        raise HTTPException(status_code=503, detail="Email delivery is not configured yet.")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(body)
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as server:
        server.starttls()
        server.login(username, password)
        server.send_message(msg)

def issue_email_token(session: Session, user: User, purpose: str, subject: str, intro: str):
    raw = new_token()
    record = AuthToken(
        id=secrets.token_hex(16), user_id=user.id, token_hash=digest(raw),
        purpose=purpose, expires_at=datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    )
    session.add(record)
    session.commit()
    frontend = os.getenv("OQYVA_FRONTEND_URL", "https://oqyva-frontend.onrender.com")
    link = f"{frontend}/?{purpose}_token={raw}"
    try:
        send_email(user.email, subject, f"{intro}\n\nפתח את הקישור הבא להמשך:\n{link}\n\nהקישור תקף למשך 24 שעות.")
    except Exception:
        session.delete(record)
        session.commit()
        raise

class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=20, max_length=10000)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    display_name: str = Field(default="", max_length=80)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class EmailRequest(BaseModel):
    email: EmailStr

class TokenRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)

class ResetRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=10, max_length=128)

def current_user(authorization: str | None = Header(default=None), session: Session = Depends(db_session)):
    require_config()
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        payload = jwt.decode(authorization[7:], JWT_SECRET, algorithms=["HS256"], issuer=JWT_ISSUER)
        user = session.get(User, payload.get("sub"))
    except (jwt.InvalidTokenError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid or expired session.")
    if user is None:
        raise HTTPException(status_code=401, detail="Account not found.")
    return user

@router.get("/status")
def auth_status():
    database_configured = bool(DATABASE_URL and engine is not None)
    database_connected = False
    if database_configured:
        try:
            from sqlalchemy import text
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            database_connected = True
        except Exception:
            database_connected = False
    email_configured = all(os.getenv(name) for name in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM"))
    return {
        "database_configured": database_configured,
        "database_connected": database_connected,
        "email_configured": email_configured,
        "auth_secret_configured": bool(JWT_SECRET),
    }


@router.get("/google/config")
def google_config():
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured yet.")
    return {"client_id": client_id}


@router.post("/google")
def google_login(payload: GoogleLoginRequest, session: Session = Depends(db_session)):
    require_config()
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured yet.")
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as google_requests
        claims = id_token.verify_oauth2_token(
            payload.credential, google_requests.Request(), audience=client_id
        )
    except Exception as exc:
        # Log the verification failure server-side without ever logging the Google credential.
        logger.exception("Google ID token verification failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=401, detail="Google sign-in token is invalid or expired.") from exc

    email = str(claims.get("email", "")).strip().lower()
    if not email or claims.get("email_verified") is not True:
        raise HTTPException(status_code=401, detail="Google did not verify this email address.")

    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            id=secrets.token_hex(16),
            email=email,
            password_hash=password_hash.hash(new_token()),
            display_name=str(claims.get("name", "")).strip()[:80],
            email_verified=True,
        )
        session.add(user)
    else:
        user.email_verified = True
        if not user.display_name:
            user.display_name = str(claims.get("name", "")).strip()[:80]
    session.commit()
    return {
        "access_token": access_token(user),
        "token_type": "bearer",
        "expires_in": ACCESS_MINUTES * 60,
        "user": {"id": user.id, "email": user.email, "display_name": user.display_name},
    }


@router.on_event("startup")
def initialize_auth_tables():
    if engine is not None:
        Base.metadata.create_all(bind=engine)

@router.post("/register")
def register(payload: RegisterRequest, session: Session = Depends(db_session)):
    require_config()
    email = str(payload.email).strip().lower()
    if session.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(id=secrets.token_hex(16), email=email,
                password_hash=password_hash.hash(payload.password),
                display_name=payload.display_name.strip())
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        if session.scalar(select(User).where(User.email == email)):
            raise HTTPException(status_code=409, detail="An account with this email already exists.")
        raise

    try:
        issue_email_token(session, user, "verify", "אימות כתובת האימייל שלך ב־OQYVA",
                          "ברוך הבא ל־OQYVA. כדי להפעיל את החשבון, אמת את כתובת האימייל שלך.")
    except Exception as exc:
        # Do not leave an unusable, unverified account when email delivery fails.
        session.rollback()
        existing_user = session.get(User, user.id)
        if existing_user is not None:
            session.delete(existing_user)
            session.commit()
        if isinstance(exc, HTTPException):
            raise
        logger.exception("Registration verification email delivery failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail="We couldn't send the verification email. Please try again later.") from exc

    return {"status": "verification_sent", "message": "Check your email to verify your account."}

@router.post("/verify-email")
def verify_email(payload: TokenRequest, session: Session = Depends(db_session)):
    require_config()
    record = session.scalar(select(AuthToken).where(
        AuthToken.token_hash == digest(payload.token), AuthToken.purpose == "verify",
        AuthToken.used_at.is_(None)))
    now = datetime.now(timezone.utc)
    if not record or record.expires_at <= now:
        raise HTTPException(status_code=400, detail="Verification link is invalid or expired.")
    user = session.get(User, record.user_id)
    if not user:
        raise HTTPException(status_code=400, detail="Account not found.")
    user.email_verified = True
    record.used_at = now
    session.commit()
    return {"status": "verified", "message": "Email verified. You can now sign in."}

@router.post("/login")
def login(payload: LoginRequest, session: Session = Depends(db_session)):
    require_config()
    email = str(payload.email).strip().lower()
    user = session.scalar(select(User).where(User.email == email))
    if not user or not password_hash.verify(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Please verify your email before signing in.")
    return {"access_token": access_token(user), "token_type": "bearer",
            "expires_in": ACCESS_MINUTES * 60,
            "user": {"id": user.id, "email": user.email, "display_name": user.display_name}}

@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "display_name": user.display_name,
            "email_verified": user.email_verified}

@router.post("/forgot-password")
def forgot_password(payload: EmailRequest, session: Session = Depends(db_session)):
    require_config()
    email = str(payload.email).strip().lower()
    user = session.scalar(select(User).where(User.email == email))
    if user and user.email_verified:
        issue_email_token(session, user, "reset", "איפוס סיסמה ל־OQYVA",
                          "התקבלה בקשה לאיפוס הסיסמה שלך.")
    return {"status": "accepted", "message": "If the account exists, reset instructions will be sent."}

@router.post("/reset-password")
def reset_password(payload: ResetRequest, session: Session = Depends(db_session)):
    require_config()
    record = session.scalar(select(AuthToken).where(
        AuthToken.token_hash == digest(payload.token), AuthToken.purpose == "reset",
        AuthToken.used_at.is_(None)))
    now = datetime.now(timezone.utc)
    if not record or record.expires_at <= now:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired.")
    user = session.get(User, record.user_id)
    if not user:
        raise HTTPException(status_code=400, detail="Account not found.")
    user.password_hash = password_hash.hash(payload.new_password)
    record.used_at = now
    session.commit()
    return {"status": "password_updated"}

@router.post("/logout")
def logout():
    # Access tokens are short-lived; the client deletes its token on logout.
    return {"status": "signed_out"}
