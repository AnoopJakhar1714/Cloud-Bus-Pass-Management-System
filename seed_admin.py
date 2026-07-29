"""
seed_admin.py
One-time helper script to create the first admin account in Firebase Auth
and register it in the Firestore `admins` collection.

Usage:
    python seed_admin.py

Reads ADMIN_EMAIL / ADMIN_PASSWORD from .env (see config.py).
Run this once after setting up Firebase, then log in at /admin/login.
"""

import logging
from config import get_config
import auth
import firebase_db as db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Config = get_config()


def seed_admin():
    email = Config.ADMIN_EMAIL
    password = Config.ADMIN_PASSWORD

    existing = db.get_admin_by_email(email)
    if existing:
        print(f"Admin account already exists for {email}. Nothing to do.")
        return

    try:
        auth_response = auth.register_user(email, password)
        uid = auth_response["localId"]
    except Exception as exc:
        error_msg = str(exc)
        if "EMAIL_EXISTS" in error_msg:
            print(
                f"A Firebase Auth account for {email} already exists, but it has "
                "no matching admin document. Attempting to sign in to retrieve its UID..."
            )
            login_response = auth.login_user(email, password)
            uid = login_response["localId"]
        else:
            print(f"Failed to create admin auth account: {exc}")
            return

    db.create_admin(uid, {
        "email": email,
        "full_name": "System Administrator",
        "role": "admin",
    })

    print(f"✅ Admin account ready. Login at /admin/login with:\n   Email: {email}\n   Password: {password}")


if __name__ == "__main__":
    seed_admin()
