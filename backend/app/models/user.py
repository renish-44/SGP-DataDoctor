from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, model_validator


class UserRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self) -> "UserRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class UserUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    ai_api_key: Optional[str] = None


class AdminUserStatusRequest(BaseModel):
    account_status: str = Field(..., pattern="^(active|inactive)$")


class AdminProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(None, min_length=6, max_length=128)
    confirm_password: Optional[str] = Field(None, min_length=6, max_length=128)

    @model_validator(mode="after")
    def validate_password_change(self) -> "AdminProfileUpdateRequest":
        if self.new_password is not None:
            if not self.current_password:
                raise ValueError("Current password is required to set a new password.")
            if self.new_password != self.confirm_password:
                raise ValueError("New passwords do not match.")
        return self


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str = "user"
    account_status: str = "active"
    ai_provider: str = "ollama"
    ai_model: Optional[str] = None
    has_api_key: bool = False
    must_change_password: bool = False
    last_login: Optional[datetime] = None
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
