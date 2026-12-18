"""Pydantic schemas for auth requests and responses."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class SignupRequest(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="Password (min 12, max 128 chars)")
    full_name: str | None = Field(default=None, description="Optional user full name")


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
