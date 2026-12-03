"""
CLI utility to create or promote an EstateFinder administrator account.

Public API registration (`/api/auth/register`) strictly forbids creating admin accounts.
Use this local management script to provision an authorized admin in MongoDB.

Usage:
    python create_admin.py --email admin@example.com --name "Site Admin" --password "YourStrongPassword"
"""

import argparse
from datetime import datetime, timezone

from database import db_manager
from models import UserRole
from services.auth_service import hash_password


def create_or_promote_admin(email: str, name: str, password: str) -> None:
    """Create a new admin user or promote an existing user by email."""
    connected, message = db_manager.verify_connection()
    if not connected:
        print(f"Cannot connect to database: {message}")
        return

    normalized_email = email.strip().lower()
    if len(password) < 8:
        print("Error: Password must be at least 8 characters long.")
        return

    users = db_manager.get_users_collection()
    existing = users.find_one({"email": normalized_email})
    if existing is not None:
        users.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "role": UserRole.ADMIN.value,
                    "name": name.strip() or existing["name"],
                    "password_hash": hash_password(password),
                }
            },
        )
        print(f"Updated existing user '{normalized_email}' to role 'admin'.")
    else:
        users.insert_one(
            {
                "name": name.strip() or "Administrator",
                "email": normalized_email,
                "password_hash": hash_password(password),
                "role": UserRole.ADMIN.value,
                "created_at": datetime.now(timezone.utc),
            }
        )
        print(f"Created new administrator account '{normalized_email}'.")

    db_manager.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create or promote an EstateFinder administrator.")
    parser.add_argument("--email", required=True, help="Admin email address")
    parser.add_argument("--name", default="EstateFinder Admin", help="Display name")
    parser.add_argument("--password", required=True, help="Password (minimum 8 characters)")
    args = parser.parse_args()
    create_or_promote_admin(email=args.email, name=args.name, password=args.password)
