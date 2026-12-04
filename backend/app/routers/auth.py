import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..config import get_settings
from ..database import get_db, seed_admin_user, seed_demo_user
from ..models.audit import log_audit
from ..models.user import (
    AuthResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    UserUpdateRequest,
)
from ..utils.email_service import send_password_reset_email
from ..utils.limiter import limiter
from ..utils.monitoring import record_login_event
from ..utils.security import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user(doc: Dict[str, Any]) -> UserResponse:
    return UserResponse(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        role=doc.get("role", "user"),
        account_status=doc.get("account_status", "active"),
        ai_provider=doc.get("ai_provider", "ollama"),
        ai_model=doc.get("ai_model"),
        has_api_key=bool(doc.get("ai_api_key")),
        must_change_password=bool(doc.get("must_change_password", False)),
        last_login=doc.get("last_login"),
        created_at=doc.get("created_at", datetime.now(timezone.utc)),
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def register(request: Request, payload: UserRegisterRequest, db: AsyncIOMotorDatabase = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = datetime.now(timezone.utc)
    user_doc = {
        "name": payload.name.strip(),
        "email": email,
        "password_hash": hash_password(payload.password),
        "role": "user",
        "account_status": "active",
        "ai_provider": "ollama",
        "ai_model": None,
        "ai_api_key": None,
        "last_login": now,
        "created_at": now,
    }
    res = await db.users.insert_one(user_doc)
    user_doc["_id"] = res.inserted_id

    await log_audit(db, str(res.inserted_id), "REGISTER", details={"email": email})
    token = create_access_token({"sub": str(res.inserted_id), "email": email, "role": "user"})
    return AuthResponse(access_token=token, user=_serialize_user(user_doc))


@router.post("/login", response_model=AuthResponse)
@limiter.limit("20/minute")
async def login(request: Request, payload: UserLoginRequest, db: AsyncIOMotorDatabase = Depends(get_db)):
    email = payload.email.lower().strip()
    settings = get_settings()
    user = await db.users.find_one({"email": email})
    if (
        not user
        and settings.ENVIRONMENT == "development"
        and settings.ENABLE_DEMO_USER
        and email == settings.DEMO_USER_EMAIL.lower().strip()
    ):
        await seed_demo_user(db)
        user = await db.users.find_one({"email": email})

    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        await record_login_event(
            db,
            request,
            email=email,
            user_id=str(user["_id"]) if user else None,
            status="failed",
            event_type="user_login",
            reason="invalid_credentials",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.get("account_status", "active") != "active":
        await record_login_event(
            db,
            request,
            email=email,
            user_id=str(user["_id"]),
            status="failed",
            event_type="user_login",
            reason="account_inactive",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact an administrator.",
        )

    now = datetime.now(timezone.utc)
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"last_login": now}})
    user["last_login"] = now

    await record_login_event(
        db,
        request,
        email=email,
        user_id=str(user["_id"]),
        status="success",
        event_type="user_login",
    )
    await log_audit(db, str(user["_id"]), "LOGIN", details={"email": email})
    role = user.get("role", "user")
    token = create_access_token({"sub": str(user["_id"]), "email": email, "role": role})
    return AuthResponse(access_token=token, user=_serialize_user(user))


@router.post("/admin/login", response_model=AuthResponse)
@limiter.limit("15/minute")
async def admin_login(request: Request, payload: UserLoginRequest, db: AsyncIOMotorDatabase = Depends(get_db)):
    email = payload.email.lower().strip()
    settings = get_settings()
    user = await db.users.find_one({"email": email})
    if (
        not user
        and settings.ENABLE_ADMIN_SEED
        and email == settings.ADMIN_EMAIL.lower().strip()
    ):
        await seed_admin_user(db)
        user = await db.users.find_one({"email": email})

    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        await record_login_event(
            db,
            request,
            email=email,
            user_id=str(user["_id"]) if user else None,
            status="failed",
            event_type="admin_login",
            reason="invalid_credentials",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator credentials.",
        )

    if user.get("account_status", "active") != "active":
        await record_login_event(
            db,
            request,
            email=email,
            user_id=str(user["_id"]),
            status="failed",
            event_type="admin_login",
            reason="account_inactive",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator account is deactivated.",
        )

    if user.get("role") != "admin":
        await record_login_event(
            db,
            request,
            email=email,
            user_id=str(user["_id"]),
            status="suspicious",
            event_type="admin_login",
            reason="non_admin_privilege_attempt",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )

    now = datetime.now(timezone.utc)
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"last_login": now}})
    user["last_login"] = now

    await record_login_event(
        db,
        request,
        email=email,
        user_id=str(user["_id"]),
        status="success",
        event_type="admin_login",
    )
    await log_audit(db, str(user["_id"]), "ADMIN_LOGIN", details={"email": email})
    token = create_access_token({"sub": str(user["_id"]), "email": email, "role": "admin"})
    return AuthResponse(access_token=token, user=_serialize_user(user))


@router.post("/logout")
async def logout(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    await log_audit(db, current_user["id"], "LOGOUT")
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/me", response_model=UserResponse)
async def update_me(
    payload: UserUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    updates: Dict[str, Any] = {}
    if payload.name is not None:
        updates["name"] = payload.name.strip()
    if payload.ai_provider is not None:
        provider = payload.ai_provider.lower().strip()
        if provider not in {"ollama", "openai", "gemini", "claude", "groq"}:
            raise HTTPException(status_code=400, detail="Unsupported AI provider.")
        updates["ai_provider"] = provider
    if payload.ai_model is not None:
        updates["ai_model"] = payload.ai_model.strip() or None
    if payload.ai_api_key is not None:
        updates["ai_api_key"] = payload.ai_api_key.strip() or None

    if updates:
        await db.users.update_one({"_id": ObjectId(current_user["id"])}, {"$set": updates})
        await log_audit(db, current_user["id"], "UPDATE_SETTINGS", details={"fields": list(updates.keys())})

    updated = await db.users.find_one({"_id": ObjectId(current_user["id"])})
    return _serialize_user(updated)


@router.post("/forgot-password")
@limiter.limit("10/minute")
async def forgot_password(request: Request, payload: ForgotPasswordRequest, db: AsyncIOMotorDatabase = Depends(get_db)):
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    settings = get_settings()

    if not user:
        return {
            "message": "If an account with that email exists, password reset instructions have been sent.",
            "email_sent": settings.smtp_configured,
        }

    reset_token = secrets.token_urlsafe(24)
    await db.password_resets.insert_one({
        "user_id": user["_id"],
        "email": email,
        "token": reset_token,
        "used": False,
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=30),
        "created_at": datetime.now(timezone.utc),
    })

    if settings.smtp_configured:
        try:
            await send_password_reset_email(
                to_email=email,
                user_name=user.get("name", ""),
                reset_token=reset_token,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to send password reset email via SMTP: {exc}",
            ) from exc

        await log_audit(db, str(user["_id"]), "FORGOT_PASSWORD_EMAIL_SENT", details={"email": email})
        return {
            "message": "Password reset instructions have been sent to your email.",
            "email_sent": True,
        }

    response: Dict[str, Any] = {
        "message": "Password reset token generated. Valid for 30 minutes.",
        "email_sent": False,
    }
    if settings.ENVIRONMENT == "development":
        response["reset_token"] = reset_token
    return response


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, db: AsyncIOMotorDatabase = Depends(get_db)):
    record = await db.password_resets.find_one({"token": payload.token, "used": False})
    if not record:
        raise HTTPException(status_code=400, detail="Invalid or already used reset token.")

    expires_at = record["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Password reset token has expired.")

    await db.users.update_one(
        {"_id": record["user_id"]},
        {"$set": {"password_hash": hash_password(payload.new_password)}},
    )
    await db.password_resets.update_one({"_id": record["_id"]}, {"$set": {"used": True}})
    await log_audit(db, str(record["user_id"]), "RESET_PASSWORD")
    return {"message": "Password has been reset successfully. You can now log in."}
