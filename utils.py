"""
utils.py
General-purpose helper functions: input validation, secure file upload to
Firebase Storage, password strength checks, and misc formatting helpers.
"""

import os
import re
import uuid
import logging
from datetime import datetime
from werkzeug.utils import secure_filename

from firebase_config import get_bucket
from config import get_config

Config = get_config()
logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_REGEX = re.compile(r"^[6-9]\d{9}$")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def is_valid_email(email):
    return bool(email) and bool(EMAIL_REGEX.match(email.strip()))


def is_valid_phone(phone):
    return bool(phone) and bool(PHONE_REGEX.match(phone.strip()))


def is_strong_password(password):
    """At least 8 chars, 1 uppercase, 1 lowercase, 1 digit."""
    if not password or len(password) < 8:
        return False
    if not re.search(r"[A-Z]", password):
        return False
    if not re.search(r"[a-z]", password):
        return False
    if not re.search(r"\d", password):
        return False
    return True


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def sanitize_text(value, max_len=255):
    if value is None:
        return ""
    return str(value).strip()[:max_len]


# ---------------------------------------------------------------------------
# Firebase Storage upload
# ---------------------------------------------------------------------------
def upload_file_to_storage(file_storage, folder, uid):
    """
    Uploads a Werkzeug FileStorage object to Firebase Storage under
    <folder>/<uid>/<uuid>_<secure_filename>, makes it public, and returns
    the public URL. Raises ValueError on invalid file type.
    """
    if not file_storage or file_storage.filename == "":
        return ""

    if not allowed_file(file_storage.filename):
        raise ValueError(
            f"File type not allowed. Allowed types: {', '.join(Config.ALLOWED_EXTENSIONS)}"
        )

    filename = secure_filename(file_storage.filename)
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    blob_path = f"{folder}/{uid}/{unique_name}"

    bucket = get_bucket()
    blob = bucket.blob(blob_path)
    blob.upload_from_file(file_storage, content_type=file_storage.content_type)
    blob.make_public()

    logger.info("Uploaded file to Firebase Storage: %s", blob_path)
    return blob.public_url


def upload_bytes_to_storage(data_bytes, folder, uid, filename, content_type="application/octet-stream"):
    """Upload raw bytes (e.g. generated PDFs/QR codes) to Firebase Storage."""
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    blob_path = f"{folder}/{uid}/{unique_name}"

    bucket = get_bucket()
    blob = bucket.blob(blob_path)
    blob.upload_from_string(data_bytes, content_type=content_type)
    blob.make_public()

    logger.info("Uploaded generated file to Firebase Storage: %s", blob_path)
    return blob.public_url


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def format_date(iso_string, fmt="%d %b %Y"):
    if not iso_string:
        return ""
    try:
        dt = datetime.fromisoformat(iso_string)
        return dt.strftime(fmt)
    except (ValueError, TypeError):
        return iso_string


def is_pass_expired(expiry_iso):
    try:
        expiry = datetime.fromisoformat(expiry_iso)
        return datetime.utcnow() > expiry
    except (ValueError, TypeError):
        return False


def days_until_expiry(expiry_iso):
    try:
        expiry = datetime.fromisoformat(expiry_iso)
        delta = expiry - datetime.utcnow()
        return delta.days
    except (ValueError, TypeError):
        return None
