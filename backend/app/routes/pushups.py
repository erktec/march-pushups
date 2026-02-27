"""
Pushup entry routes.
"""
import logging
from datetime import date, datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_active_user
from app.db import get_db
from app.models import User, PushupEntry
from app.schemas import (
    PushupEntryCreate,
    PushupEntryUpdate,
    PushupEntryResponse,
    PushupEntryWithUser
)

logger = logging.getLogger(__name__)
router = APIRouter()


def validate_date_not_future(entry_date: date) -> None:
    """Validate that entry_date is not in the future."""
    today = date.today()
    if entry_date > today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot enter pushups for future dates"
        )


@router.post("/", response_model=PushupEntryResponse)
async def create_pushup_entry(
    entry: PushupEntryCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new pushup entry."""
    validate_date_not_future(entry.entry_date)
    
    if entry.count < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pushup count cannot be negative"
        )
    
    # Check if entry already exists for this user and date
    result = await db.execute(
        select(PushupEntry).where(
            and_(
                PushupEntry.user_id == current_user.id,
                PushupEntry.entry_date == entry.entry_date
            )
        )
    )
    existing_entry = result.scalar_one_or_none()
    
    if existing_entry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Entry already exists for {entry.entry_date}. Use update instead."
        )
    
    # Create new entry
    pushup_entry = PushupEntry(
        user_id=current_user.id,
        entry_date=entry.entry_date,
        count=entry.count
    )
    db.add(pushup_entry)
    await db.commit()
    await db.refresh(pushup_entry)
    
    logger.info(f"User {current_user.username} created pushup entry: {entry.count} on {entry.entry_date}")
    return pushup_entry


@router.get("/", response_model=List[PushupEntryResponse])
async def get_pushup_entries(
    start_date: Optional[date] = Query(None, description="Start date filter"),
    end_date: Optional[date] = Query(None, description="End date filter"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get pushup entries. Users can only see their own entries unless they're viewing all."""
    query = select(PushupEntry)
    
    # If user_id is specified, check if it's the current user
    if user_id is not None and user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own entries"
        )
    
    # Filter by user (default to current user)
    if user_id is None:
        query = query.where(PushupEntry.user_id == current_user.id)
    else:
        query = query.where(PushupEntry.user_id == user_id)
    
    # Apply date filters
    if start_date:
        query = query.where(PushupEntry.entry_date >= start_date)
    if end_date:
        query = query.where(PushupEntry.entry_date <= end_date)
    
    query = query.order_by(PushupEntry.entry_date.desc())
    
    result = await db.execute(query)
    entries = result.scalars().all()
    return list(entries)


@router.get("/all", response_model=List[PushupEntryWithUser])
async def get_all_pushup_entries(
    start_date: Optional[date] = Query(None, description="Start date filter"),
    end_date: Optional[date] = Query(None, description="End date filter"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all pushup entries from all users (for dashboard)."""
    query = select(PushupEntry, User).join(User)
    
    # Apply date filters
    if start_date:
        query = query.where(PushupEntry.entry_date >= start_date)
    if end_date:
        query = query.where(PushupEntry.entry_date <= end_date)
    
    query = query.order_by(PushupEntry.entry_date.desc())
    
    result = await db.execute(query)
    rows = result.all()
    
    entries = []
    for pushup_entry, user in rows:
        entry_dict = {
            **pushup_entry.__dict__,
            "user": {"username": user.username, "id": user.id}
        }
        entries.append(PushupEntryWithUser(**entry_dict))
    
    return entries


@router.get("/{entry_id}", response_model=PushupEntryResponse)
async def get_pushup_entry(
    entry_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific pushup entry."""
    result = await db.execute(
        select(PushupEntry).where(PushupEntry.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entry not found"
        )
    
    # Check if user owns this entry
    if entry.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own entries"
        )
    
    return entry


@router.put("/{entry_id}", response_model=PushupEntryResponse)
async def update_pushup_entry(
    entry_id: int,
    entry_update: PushupEntryUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a pushup entry."""
    result = await db.execute(
        select(PushupEntry).where(PushupEntry.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entry not found"
        )
    
    # Check if user owns this entry
    if entry.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own entries"
        )
    
    # Validate date is not in future
    validate_date_not_future(entry.entry_date)
    
    if entry_update.count < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pushup count cannot be negative"
        )
    
    # Update entry
    entry.count = entry_update.count
    entry.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(entry)
    
    logger.info(f"User {current_user.username} updated pushup entry {entry_id}: {entry_update.count}")
    return entry


@router.delete("/{entry_id}")
async def delete_pushup_entry(
    entry_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a pushup entry."""
    result = await db.execute(
        select(PushupEntry).where(PushupEntry.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entry not found"
        )
    
    # Check if user owns this entry
    if entry.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own entries"
        )
    
    await db.delete(entry)
    await db.commit()
    
    logger.info(f"User {current_user.username} deleted pushup entry {entry_id}")
    return {"message": "Entry deleted successfully"}
