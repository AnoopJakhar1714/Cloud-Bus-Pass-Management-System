"""
firebase_db.py
Data access layer (DAL) that wraps all Firestore reads/writes.
Collections used:
    users, applications, bus_passes, admins, notifications
Keeping every Firestore query in this single module makes the rest of the
codebase (app.py) database-agnostic and easy to unit test / swap later.
"""

import logging
import uuid
from datetime import datetime, timedelta

from google.cloud.firestore_v1 import FieldFilter

from firebase_config import get_db
from config import get_config

Config = get_config()
logger = logging.getLogger(__name__)

USERS = "users"
APPLICATIONS = "applications"
BUS_PASSES = "bus_passes"
ADMINS = "admins"
NOTIFICATIONS = "notifications"


# ---------------------------------------------------------------------------
# USERS
# ---------------------------------------------------------------------------
def create_user(uid, data):
    db = get_db()
    data["created_at"] = datetime.utcnow().isoformat()
    db.collection(USERS).document(uid).set(data)
    return uid


def get_user(uid):
    db = get_db()
    doc = db.collection(USERS).document(uid).get()
    return doc.to_dict() if doc.exists else None


def get_user_by_email(email):
    db = get_db()
    query = db.collection(USERS).where(filter=FieldFilter("email", "==", email)).limit(1)
    results = list(query.stream())
    if results:
        data = results[0].to_dict()
        data["uid"] = results[0].id
        return data
    return None


def update_user(uid, data):
    db = get_db()
    data["updated_at"] = datetime.utcnow().isoformat()
    db.collection(USERS).document(uid).update(data)


def count_users():
    db = get_db()
    return len(list(db.collection(USERS).stream()))


# ---------------------------------------------------------------------------
# APPLICATIONS
# ---------------------------------------------------------------------------
def create_application(uid, data):
    db = get_db()
    app_id = str(uuid.uuid4())
    data.update(
        {
            "application_id": app_id,
            "uid": uid,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
    )
    db.collection(APPLICATIONS).document(app_id).set(data)
    return app_id


def get_application(app_id):
    db = get_db()
    doc = db.collection(APPLICATIONS).document(app_id).get()
    return doc.to_dict() if doc.exists else None


def get_applications_by_user(uid):
    db = get_db()
    query = db.collection(APPLICATIONS).where(filter=FieldFilter("uid", "==", uid))
    return [d.to_dict() for d in query.stream()]


def get_all_applications(status=None):
    db = get_db()
    ref = db.collection(APPLICATIONS)
    if status:
        ref = ref.where(filter=FieldFilter("status", "==", status))
    docs = list(ref.stream())
    apps = [d.to_dict() for d in docs]
    apps.sort(key=lambda a: a.get("created_at", ""), reverse=True)
    return apps


def update_application_status(app_id, status, remarks=""):
    db = get_db()
    db.collection(APPLICATIONS).document(app_id).update(
        {
            "status": status,
            "remarks": remarks,
            "updated_at": datetime.utcnow().isoformat(),
        }
    )


def delete_application(app_id):
    db = get_db()
    db.collection(APPLICATIONS).document(app_id).delete()


def count_applications_by_status(status):
    db = get_db()
    query = db.collection(APPLICATIONS).where(filter=FieldFilter("status", "==", status))
    return len(list(query.stream()))


def search_applications(keyword):
    """Simple client-side filtered search across name / pass number / college."""
    db = get_db()
    docs = [d.to_dict() for d in db.collection(APPLICATIONS).stream()]
    keyword = keyword.lower().strip()
    results = [
        d
        for d in docs
        if keyword in d.get("full_name", "").lower()
        or keyword in d.get("college", "").lower()
        or keyword in d.get("pass_number", "").lower()
        or keyword in d.get("route", "").lower()
    ]
    return results


# ---------------------------------------------------------------------------
# BUS PASSES
# ---------------------------------------------------------------------------
def create_bus_pass(application_id, uid, data):
    db = get_db()
    pass_number = generate_pass_number()
    issue_date = datetime.utcnow()
    expiry_date = issue_date + timedelta(days=Config.PASS_VALIDITY_DAYS)

    pass_data = {
        "pass_number": pass_number,
        "application_id": application_id,
        "uid": uid,
        "issue_date": issue_date.isoformat(),
        "expiry_date": expiry_date.isoformat(),
        "status": "active",
        **data,
    }
    db.collection(BUS_PASSES).document(pass_number).set(pass_data)
    return pass_data


def get_bus_pass(pass_number):
    db = get_db()
    doc = db.collection(BUS_PASSES).document(pass_number).get()
    return doc.to_dict() if doc.exists else None


def get_bus_passes_by_user(uid):
    db = get_db()
    query = db.collection(BUS_PASSES).where(filter=FieldFilter("uid", "==", uid))
    return [d.to_dict() for d in query.stream()]


def update_bus_pass(pass_number, data):
    db = get_db()
    data["updated_at"] = datetime.utcnow().isoformat()
    db.collection(BUS_PASSES).document(pass_number).update(data)


def generate_pass_number():
    return "BP-" + datetime.utcnow().strftime("%Y%m") + "-" + uuid.uuid4().hex[:8].upper()


# ---------------------------------------------------------------------------
# ADMINS
# ---------------------------------------------------------------------------
def get_admin_by_email(email):
    db = get_db()
    query = db.collection(ADMINS).where(filter=FieldFilter("email", "==", email)).limit(1)
    results = list(query.stream())
    if results:
        data = results[0].to_dict()
        data["uid"] = results[0].id
        return data
    return None


def create_admin(uid, data):
    db = get_db()
    data["created_at"] = datetime.utcnow().isoformat()
    db.collection(ADMINS).document(uid).set(data)
    return uid


# ---------------------------------------------------------------------------
# NOTIFICATIONS
# ---------------------------------------------------------------------------
def create_notification(uid, message, ntype="info"):
    db = get_db()
    note_id = str(uuid.uuid4())
    db.collection(NOTIFICATIONS).document(note_id).set(
        {
            "id": note_id,
            "uid": uid,
            "message": message,
            "type": ntype,
            "read": False,
            "created_at": datetime.utcnow().isoformat(),
        }
    )
    return note_id


def get_notifications_by_user(uid, limit=20):
    db = get_db()
    query = (
        db.collection(NOTIFICATIONS)
        .where(filter=FieldFilter("uid", "==", uid))
        .limit(limit)
    )
    notes = [d.to_dict() for d in query.stream()]
    notes.sort(key=lambda n: n.get("created_at", ""), reverse=True)
    return notes


# ---------------------------------------------------------------------------
# REPORTS / DASHBOARD STATS
# ---------------------------------------------------------------------------
def get_dashboard_stats():
    return {
        "total_users": count_users(),
        "pending": count_applications_by_status("pending"),
        "approved": count_applications_by_status("approved"),
        "rejected": count_applications_by_status("rejected"),
    }
