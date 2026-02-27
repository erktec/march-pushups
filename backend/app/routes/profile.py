"""
Profile management routes.
"""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_active_user, verify_password, get_password_hash
from app.db import get_db
from app.models import User
from app.templates_shared import templates

router = APIRouter()


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    """User profile page - users can edit their own username and password"""
    # User data will be loaded via JavaScript from /api/auth/me
    return templates.TemplateResponse(
        "profile/profile.html",
        {
            "request": request
        }
    )


@router.post("/profile/update")
async def update_profile(
    request: Request,
    username: str = Form(None),
    current_password: str = Form(None),
    new_password: str = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user's own profile"""
    
    # Update username if provided
    if username and username != current_user.username:
        # Check if new username already exists
        result = await db.execute(select(User).where(User.username == username))
        existing = result.scalar_one_or_none()
        if existing:
            return JSONResponse(
                status_code=400,
                content={"error": "Username already exists"}
            )
        current_user.username = username
    
    # Update password if provided
    if new_password:
        # Require current password to change password
        if not current_password:
            return JSONResponse(
                status_code=400,
                content={"error": "Current password is required to change password"}
            )
        
        # Verify current password
        if not verify_password(current_password, current_user.password_hash):
            return JSONResponse(
                status_code=400,
                content={"error": "Current password is incorrect"}
            )
        
        # Validate new password
        if len(new_password) < 6:
            return JSONResponse(
                status_code=400,
                content={"error": "New password must be at least 6 characters"}
            )
        
        current_user.password_hash = get_password_hash(new_password)
    
    await db.commit()
    await db.refresh(current_user)
    
    return JSONResponse(
        status_code=200,
        content={"success": True, "message": "Profile updated successfully"}
    )
