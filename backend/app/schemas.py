"""
Pydantic schemas for request/response validation.
"""
from datetime import date, datetime
from typing import Optional, List

from pydantic import BaseModel


# Auth schemas
class Token(BaseModel):
    """Token response."""
    access_token: str
    token_type: str


class LoginRequest(BaseModel):
    """Login request."""
    username: str
    password: str


class RegisterRequest(BaseModel):
    """Registration request."""
    username: str
    password: str


# User schemas
class UserBase(BaseModel):
    """Base user schema."""
    username: str


class UserResponse(UserBase):
    """User response schema."""
    id: int
    created_at: datetime
    is_active: bool
    last_login_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Pushup entry schemas
class PushupEntryBase(BaseModel):
    """Base pushup entry schema."""
    entry_date: date
    count: int


class PushupEntryCreate(PushupEntryBase):
    """Pushup entry creation schema."""
    pass


class PushupEntryUpdate(BaseModel):
    """Pushup entry update schema."""
    count: int


class PushupEntryResponse(PushupEntryBase):
    """Pushup entry response schema."""
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PushupEntryWithUser(PushupEntryResponse):
    """Pushup entry with user info."""
    user: UserBase

    class Config:
        from_attributes = True


# Dashboard schemas
class UserStats(BaseModel):
    """User statistics."""
    user_id: int
    username: str
    total_pushups: int
    days_active: int
    average_per_day: float


class DashboardStats(BaseModel):
    """Dashboard statistics."""
    total_users: int
    total_pushups: int
    leaderboard: List[UserStats]
