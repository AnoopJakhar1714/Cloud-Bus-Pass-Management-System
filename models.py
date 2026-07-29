"""
models.py
Lightweight data-model / schema helpers for Firestore documents.
Firestore is schema-less, so these classes exist to document the expected
shape of each collection and to build clean dicts before writing to the DB.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class User:
    uid: str
    full_name: str
    email: str
    phone: str = ""
    address: str = ""
    profile_photo_url: str = ""
    created_at: str = ""

    def to_dict(self):
        return {
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "profile_photo_url": self.profile_photo_url,
        }


@dataclass
class Application:
    uid: str
    full_name: str
    email: str
    phone: str
    college: str
    course: str
    route: str
    source: str
    destination: str
    photo_url: str = ""
    aadhaar_url: str = ""
    college_id_url: str = ""
    status: str = "pending"
    remarks: str = ""
    application_type: str = "new"  # new | renewal

    def to_dict(self):
        return {
            "uid": self.uid,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "college": self.college,
            "course": self.course,
            "route": self.route,
            "source": self.source,
            "destination": self.destination,
            "photo_url": self.photo_url,
            "aadhaar_url": self.aadhaar_url,
            "college_id_url": self.college_id_url,
            "status": self.status,
            "remarks": self.remarks,
            "application_type": self.application_type,
        }


@dataclass
class BusPass:
    pass_number: str
    uid: str
    application_id: str
    full_name: str
    college: str
    route: str
    source: str
    destination: str
    photo_url: str = ""
    issue_date: str = ""
    expiry_date: str = ""
    status: str = "active"
    qr_code_url: str = ""
    pdf_url: str = ""


@dataclass
class Admin:
    uid: str
    email: str
    full_name: str
    role: str = "admin"


@dataclass
class Notification:
    uid: str
    message: str
    type: str = "info"
    read: bool = False
