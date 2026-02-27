"""
Script to check users in database.
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from app.db import AsyncSessionLocal, init_db
from app.models import User
from app.auth import verify_password


async def check_users():
    """Check users in database."""
    await init_db()
    
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User))
        users = result.scalars().all()
        
        print(f"Total users: {len(users)}")
        for user in users:
            print(f"  - Username: {user.username}, Active: {user.is_active}, Created: {user.created_at}")
            
            # Test password verification
            test_password = "admin123"
            if verify_password(test_password, user.password_hash):
                print(f"    ✓ Password 'admin123' matches!")
            else:
                print(f"    ✗ Password 'admin123' does NOT match")


if __name__ == "__main__":
    asyncio.run(check_users())
