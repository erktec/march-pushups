"""
User management routes for managing entries.
"""
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_active_user
from app.db import get_db
from app.models import User, PushupEntry
from app.schemas import PushupEntryResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.delete("/entries/all")
async def delete_all_entries(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete all pushup entries for the current user."""
    # Get all user's entries
    result = await db.execute(
        select(PushupEntry).where(PushupEntry.user_id == current_user.id)
    )
    entries = result.scalars().all()
    
    if not entries:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No entries found to delete"
        )
    
    # Delete all entries
    for entry in entries:
        await db.delete(entry)
    
    await db.commit()
    
    logger.info(f"User {current_user.username} deleted all {len(entries)} entries")
    return {
        "message": f"Successfully deleted {len(entries)} entries",
        "deleted_count": len(entries)
    }


@router.get("/entries/stats")
async def get_user_entry_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get statistics about user's entries."""
    # Get total entries count
    count_result = await db.execute(
        select(func.count(PushupEntry.id)).where(PushupEntry.user_id == current_user.id)
    )
    total_entries = count_result.scalar() or 0
    
    # Get total pushups
    total_result = await db.execute(
        select(func.sum(PushupEntry.count)).where(PushupEntry.user_id == current_user.id)
    )
    total_pushups = total_result.scalar() or 0
    
    # Get date range
    date_range_result = await db.execute(
        select(
            func.min(PushupEntry.entry_date).label('first_date'),
            func.max(PushupEntry.entry_date).label('last_date')
        ).where(PushupEntry.user_id == current_user.id)
    )
    date_range = date_range_result.first()
    first_date = date_range.first_date if date_range else None
    last_date = date_range.last_date if date_range else None
    
    return {
        "total_entries": total_entries,
        "total_pushups": total_pushups or 0,
        "first_entry_date": first_date.isoformat() if first_date else None,
        "last_entry_date": last_date.isoformat() if last_date else None
    }


@router.get("/entries")
async def get_user_entries_paginated(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=50, description="Entries per page"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get paginated list of user's entries with pagination metadata."""
    from fastapi import Response
    from fastapi.responses import JSONResponse
    
    # Calculate offset
    offset = (page - 1) * per_page
    
    # Get total count
    count_result = await db.execute(
        select(func.count(PushupEntry.id)).where(PushupEntry.user_id == current_user.id)
    )
    total_count = count_result.scalar() or 0
    
    # Get paginated entries
    entries_result = await db.execute(
        select(PushupEntry)
        .where(PushupEntry.user_id == current_user.id)
        .order_by(desc(PushupEntry.entry_date))
        .limit(per_page)
        .offset(offset)
    )
    entries = entries_result.scalars().all()
    
    # Calculate pagination info
    total_pages = (total_count + per_page - 1) // per_page if total_count > 0 else 0
    
    # Return entries with pagination metadata
    from app.schemas import PushupEntryResponse
    return JSONResponse(content={
        "entries": [PushupEntryResponse.model_validate(entry).model_dump(mode='json') for entry in entries],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total_count,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1
        }
    })
