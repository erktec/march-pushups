"""
Script to create an admin user.
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from app.db import AsyncSessionLocal, init_db
from app.models import User
from app.auth import get_password_hash


async def create_admin():
    """Create admin user if it doesn't exist."""
    # Initialize database
    await init_db()
    
    async with AsyncSessionLocal() as db:
        # Check if admin user exists
        result = await db.execute(select(User).where(User.username == "admin"))
        admin_user = result.scalar_one_or_none()
        
        if admin_user:
            print("Admin user already exists!")
            print(f"Username: {admin_user.username}")
            return
        
        # Create admin user
        admin_password = "admin123"  # Change this password after first login!
        admin_user = User(
            username="admin",
            password_hash=get_password_hash(admin_password),
            is_active=True
        )
        db.add(admin_user)
        await db.commit()
        
        print("=" * 50)
        print("Admin user created successfully!")
        print("=" * 50)
        print(f"Username: admin")
        print(f"Password: {admin_password}")
        print("=" * 50)
        print("⚠️  IMPORTANT: Change the password after first login!")
        print("=" * 50)


if __name__ == "__main__":
    asyncio.run(create_admin())
