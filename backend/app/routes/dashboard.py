"""
Dashboard routes.
"""
import logging
from datetime import date, datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_active_user
from app.db import get_db
from app.models import User, PushupEntry
from app.schemas import DashboardStats, UserStats

logger = logging.getLogger(__name__)
router = APIRouter()


def get_march_start_end():
    """Get March 1st and March 31st of current year.
    Note: Currently not used - dashboard shows all entries for testing flexibility."""
    current_year = datetime.now().year
    march_start = date(current_year, 3, 1)
    march_end = date(current_year, 3, 31)
    return march_start, march_end


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard statistics for pushup challenge."""
    # Get total users
    total_users_result = await db.execute(select(func.count(User.id)))
    total_users = total_users_result.scalar() or 0
    
    # Get total pushups (all entries, not just March)
    total_pushups_result = await db.execute(
        select(func.sum(PushupEntry.count))
    )
    total_pushups = total_pushups_result.scalar() or 0
    
    # Get leaderboard - users with their total pushups (all entries)
    leaderboard_query = (
        select(
            User.id,
            User.username,
            func.sum(PushupEntry.count).label('total_pushups'),
            func.count(func.distinct(PushupEntry.entry_date)).label('days_active')
        )
        .join(PushupEntry, User.id == PushupEntry.user_id)
        .group_by(User.id, User.username)
        .order_by(func.sum(PushupEntry.count).desc())
    )
    
    leaderboard_result = await db.execute(leaderboard_query)
    leaderboard_rows = leaderboard_result.all()
    
    leaderboard = []
    for user_id, username, total, days_active in leaderboard_rows:
        avg_per_day = total / days_active if days_active > 0 else 0.0
        leaderboard.append(UserStats(
            user_id=user_id,
            username=username,
            total_pushups=total,
            days_active=days_active,
            average_per_day=round(avg_per_day, 2)
        ))
    
    return DashboardStats(
        total_users=total_users,
        total_pushups=total_pushups,
        leaderboard=leaderboard
    )


@router.get("/user/{user_id}/stats", response_model=UserStats)
async def get_user_stats(
    user_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get statistics for a specific user."""
    # Get user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Get user's pushup stats (all entries, not just March)
    stats_query = (
        select(
            func.sum(PushupEntry.count).label('total_pushups'),
            func.count(func.distinct(PushupEntry.entry_date)).label('days_active')
        )
        .where(PushupEntry.user_id == user_id)
    )
    
    stats_result = await db.execute(stats_query)
    total, days_active = stats_result.first() or (0, 0)
    
    avg_per_day = total / days_active if days_active > 0 else 0.0
    
    return UserStats(
        user_id=user_id,
        username=user.username,
        total_pushups=total or 0,
        days_active=days_active or 0,
        average_per_day=round(avg_per_day, 2)
    )
