"""
SQLAlchemy database models.
"""
from datetime import datetime, date
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Date, Boolean, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db import Base
from app.utils.timezone import now_eastern


class User(Base):
    """User model."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=now_eastern, nullable=False)
    
    # Account status
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    
    # Login tracking
    last_login_at = Column(DateTime, nullable=True, index=True)

    # Relationships
    pushup_entries = relationship("PushupEntry", back_populates="user", cascade="all, delete-orphan")


class PushupEntry(Base):
    """Pushup entry model - tracks daily pushup counts."""
    __tablename__ = "pushup_entries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    entry_date = Column(Date, nullable=False, index=True)  # Date for which pushups were done
    count = Column(Integer, nullable=False)  # Number of pushups
    created_at = Column(DateTime, default=now_eastern, nullable=False)
    updated_at = Column(DateTime, default=now_eastern, onupdate=now_eastern, nullable=False)

    # Relationships
    user = relationship("User", back_populates="pushup_entries")
    
    # Unique constraint: one entry per user per date
    __table_args__ = (
        UniqueConstraint('user_id', 'entry_date', name='uq_user_date'),
    )
