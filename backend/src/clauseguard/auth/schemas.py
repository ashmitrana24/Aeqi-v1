"""Pydantic schemas for auth requests and responses."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class SignupRequest(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="Password (min 12, max 128 chars)")
    full_name: str | None = Field(default=None, description="Optional user full name")
    invite_code: str | None = Field(default=None, max_length=64, description="Beta invite code, when signup is invite-only")


class LoginRequest(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="Account password")
    remember_me: bool = Field(default=True, description="Remember login session (14 days) vs browser session")


class UserResponse(BaseModel):
    id: uuid.UUID = Field(..., description="User unique identifier")
    email: str = Field(..., description="User email address")
    full_name: str | None = Field(default=None, description="User full name")
    email_verified: bool = Field(..., description="Whether user email has been verified")
    created_at: datetime = Field(..., description="Account creation timestamp")
    is_admin: bool = Field(default=False, description="Whether the user may use admin-only features")


class GenericMessageResponse(BaseModel):
    message: str = Field(..., description="Status or acknowledgment message")


class RevokeSessionsResponse(BaseModel):
    revoked: int = Field(..., description="Number of other sessions signed out")


class CSRFResponse(BaseModel):
    csrf_token: str = Field(..., description="Double-submit CSRF token")


class VerifyEmailRequest(BaseModel):
    token: str = Field(..., description="Single-use email verification token")


class ResendVerificationRequest(BaseModel):
    email: str | None = Field(default=None, description="Email address to resend verification link to")


class RequestPasswordResetRequest(BaseModel):
    email: str = Field(..., description="User email address")


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., description="Single-use password reset token")
    new_password: str = Field(..., description="New account password (min 12, max 128 chars)")


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., description="New password (min 12, max 128 chars)")


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., description="Account password required for deletion confirmation")


class InviteCreateRequest(BaseModel):
    max_uses: int = Field(default=1, ge=1, le=100)
    expires_in_days: int | None = Field(default=14, ge=1, le=365)


class InviteOut(BaseModel):
    code: str
    max_uses: int
    used_count: int
    expires_at: datetime | None
    created_at: datetime


class FeedbackCreateRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    page: str | None = Field(default=None, max_length=200, description="App path the feedback was sent from")


class FeedbackOut(BaseModel):
    id: uuid.UUID
    email: str
    message: str
    page: str | None
    created_at: datetime
