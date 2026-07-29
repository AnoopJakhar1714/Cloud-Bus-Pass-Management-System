"""
auth.py
Authentication helpers: Firebase Auth sign-up/sign-in wrappers, session
management utilities, and route-protection decorators.
"""

import logging
from functools import wraps
from flask import session, redirect, url_for, flash, request

from firebase_config import get_auth
import firebase_db as db

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Firebase Auth wrappers
# ---------------------------------------------------------------------------
def register_user(email, password):
    """Create a Firebase Auth user account. Returns the auth response dict."""
    auth_client = get_auth()
    return auth_client.create_user_with_email_and_password(email, password)


def login_user(email, password):
    """Sign in a user with Firebase Auth. Returns the auth response dict."""
    auth_client = get_auth()
    return auth_client.sign_in_with_email_and_password(email, password)


def send_password_reset(email):
    auth_client = get_auth()
    return auth_client.send_password_reset_email(email)


def refresh_id_token(refresh_token):
    auth_client = get_auth()
    return auth_client.refresh(refresh_token)


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------
def start_user_session(uid, email, name, extra=None):
    session.clear()
    session["uid"] = uid
    session["email"] = email
    session["name"] = name
    session["role"] = "user"
    session.permanent = True
    if extra:
        session.update(extra)


def start_admin_session(uid, email, name):
    session.clear()
    session["uid"] = uid
    session["email"] = email
    session["name"] = name
    session["role"] = "admin"
    session.permanent = True


def end_session():
    session.clear()


def current_user():
    if "uid" in session:
        return {"uid": session["uid"], "email": session.get("email"), "name": session.get("name"), "role": session.get("role")}
    return None


# ---------------------------------------------------------------------------
# Decorators
# ---------------------------------------------------------------------------
def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "uid" not in session or session.get("role") != "user":
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "uid" not in session or session.get("role") != "admin":
            flash("Admin login required.", "warning")
            return redirect(url_for("admin_login"))
        return view_func(*args, **kwargs)

    return wrapped
