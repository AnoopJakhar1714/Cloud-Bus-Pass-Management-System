"""
firebase_config.py
Initializes Firebase Admin SDK (Firestore + Storage) and Firebase Auth (Pyrebase)
so the rest of the application can simply import the ready-to-use handles below.
"""

import os
import logging
import firebase_admin
from firebase_admin import credentials, firestore, storage
import pyrebase

from config import get_config

Config = get_config()
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Firebase Admin SDK (server-side: Firestore + Storage + token verification)
# ---------------------------------------------------------------------------
_admin_app = None
db = None
bucket = None

try:
    service_account_path = Config.FIREBASE_SERVICE_ACCOUNT_PATH
    if os.path.exists(service_account_path):
        cred = credentials.Certificate(service_account_path)
        _admin_app = firebase_admin.initialize_app(
            cred,
            {"storageBucket": Config.FIREBASE_STORAGE_BUCKET},
        )
        db = firestore.client()
        bucket = storage.bucket()
        logger.info("Firebase Admin SDK initialized successfully.")
    else:
        logger.warning(
            "serviceAccountKey.json not found at '%s'. "
            "Firestore/Storage features will not work until it is provided. "
            "See README.md -> Firebase Setup.",
            service_account_path,
        )
except Exception as exc:  # pragma: no cover - defensive startup guard
    logger.error("Failed to initialize Firebase Admin SDK: %s", exc)


# ---------------------------------------------------------------------------
# Pyrebase (client-side style Auth: email/password sign-in from the backend)
# ---------------------------------------------------------------------------
firebase_client = None
firebase_auth = None

try:
    pyrebase_config = {
        "apiKey": Config.FIREBASE_API_KEY,
        "authDomain": Config.FIREBASE_AUTH_DOMAIN,
        "projectId": Config.FIREBASE_PROJECT_ID,
        "storageBucket": Config.FIREBASE_STORAGE_BUCKET,
        "messagingSenderId": Config.FIREBASE_MESSAGING_SENDER_ID,
        "appId": Config.FIREBASE_APP_ID,
        "databaseURL": Config.FIREBASE_DATABASE_URL or "",
    }

    if Config.FIREBASE_API_KEY:
        firebase_client = pyrebase.initialize_app(pyrebase_config)
        firebase_auth = firebase_client.auth()
        logger.info("Pyrebase client initialized successfully.")
    else:
        logger.warning(
            "FIREBASE_API_KEY not set. Pyrebase auth client was not initialized. "
            "Set your Firebase web app credentials in .env"
        )
except Exception as exc:  # pragma: no cover
    logger.error("Failed to initialize Pyrebase client: %s", exc)


def get_db():
    """Return the Firestore client, raising a clear error if not configured."""
    if db is None:
        raise RuntimeError(
            "Firestore is not initialized. Make sure serviceAccountKey.json "
            "exists and FIREBASE_STORAGE_BUCKET is set in your .env file."
        )
    return db


def get_bucket():
    """Return the Firebase Storage bucket, raising a clear error if not configured."""
    if bucket is None:
        raise RuntimeError(
            "Firebase Storage is not initialized. Make sure serviceAccountKey.json "
            "exists and FIREBASE_STORAGE_BUCKET is set in your .env file."
        )
    return bucket


def get_auth():
    """Return the Pyrebase auth client, raising a clear error if not configured."""
    if firebase_auth is None:
        raise RuntimeError(
            "Firebase Auth client is not initialized. Make sure FIREBASE_API_KEY "
            "and related web app credentials are set in your .env file."
        )
    return firebase_auth
