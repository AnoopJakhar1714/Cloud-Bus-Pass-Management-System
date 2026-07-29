"""
app.py
Main Flask application entry point for the Cloud Bus Pass Management System.
Wires together auth, firebase_db, utils, pdf_generator, qr_generator and
email_service into a full set of user + admin routes.
"""

import os
import logging
from flask import (
    Flask, render_template, request, redirect, url_for, session, flash,
    jsonify, send_from_directory, abort
)

from config import get_config
import auth
import firebase_db as db
import utils
from pdf_generator import generate_and_upload_pass_pdf
from qr_generator import generate_and_upload_qr
from email_service import (
    send_application_submitted_email,
    send_application_approved_email,
    send_application_rejected_email,
)

Config = get_config()

logging.basicConfig(
    level=logging.INFO if not Config.DEBUG else logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY


# ---------------------------------------------------------------------------
# Context processors
# ---------------------------------------------------------------------------
@app.context_processor
def inject_globals():
    return {
        "app_name": Config.APP_NAME,
        "current_user": auth.current_user(),
    }


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = utils.sanitize_text(request.form.get("full_name"))
        email = utils.sanitize_text(request.form.get("email")).lower()
        phone = utils.sanitize_text(request.form.get("phone"))
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not phone:
            flash("Please fill in all required fields.", "danger")
            return render_template("register.html")

        if not utils.is_valid_email(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("register.html")

        if not utils.is_valid_phone(phone):
            flash("Please enter a valid 10-digit Indian phone number.", "danger")
            return render_template("register.html")

        if not utils.is_strong_password(password):
            flash("Password must be 8+ characters with uppercase, lowercase and a number.", "danger")
            return render_template("register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        try:
            auth_response = auth.register_user(email, password)
            uid = auth_response["localId"]

            db.create_user(uid, {
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "address": "",
                "profile_photo_url": "",
            })

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except Exception as exc:
            logger.error("Registration failed: %s", exc)
            error_msg = str(exc)
            print(exc)
            import traceback
            traceback.print_exc()
            if "EMAIL_EXISTS" in error_msg:
                flash("An account with this email already exists.", "danger")
            else:
                flash("Registration failed. Please check your Firebase configuration.", "danger")
            return render_template("register.html")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = utils.sanitize_text(request.form.get("email")).lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("login.html")

        try:
            auth_response = auth.login_user(email, password)
            uid = auth_response["localId"]

            user_data = db.get_user(uid)
            if not user_data:
                # First-time login fallback: create a minimal profile
                user_data = {"full_name": email.split("@")[0], "email": email}
                db.create_user(uid, user_data)

            auth.start_user_session(uid, email, user_data.get("full_name", ""))
            flash(f"Welcome back, {user_data.get('full_name', '')}!", "success")

            next_url = request.args.get("next")
            return redirect(next_url or url_for("dashboard"))

        except Exception as exc:
            logger.error("Login failed: %s", exc)
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

    return render_template("login.html")


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = utils.sanitize_text(request.form.get("email")).lower()
        if not utils.is_valid_email(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("login.html", show_forgot=True)
        try:
            auth.send_password_reset(email)
            flash("Password reset email sent. Please check your inbox.", "success")
        except Exception as exc:
            logger.error("Password reset failed: %s", exc)
            flash("Could not send reset email. Please verify the address is registered.", "danger")
        return redirect(url_for("login"))
    return render_template("login.html", show_forgot=True)


@app.route("/logout")
def logout():
    auth.end_session()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# User dashboard & profile
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@auth.login_required
def dashboard():
    uid = session["uid"]
    applications = db.get_applications_by_user(uid)
    passes = db.get_bus_passes_by_user(uid)
    notifications = db.get_notifications_by_user(uid, limit=5)

    applications.sort(key=lambda a: a.get("created_at", ""), reverse=True)

    active_pass = None
    for p in passes:
        if p.get("status") == "active" and not utils.is_pass_expired(p.get("expiry_date")):
            active_pass = p
            break

    return render_template(
        "dashboard.html",
        applications=applications,
        active_pass=active_pass,
        notifications=notifications,
    )


@app.route("/profile", methods=["GET", "POST"])
@auth.login_required
def profile():
    uid = session["uid"]
    user_data = db.get_user(uid)

    if request.method == "POST":
        full_name = utils.sanitize_text(request.form.get("full_name"))
        phone = utils.sanitize_text(request.form.get("phone"))
        address = utils.sanitize_text(request.form.get("address"), max_len=500)

        update_data = {"full_name": full_name, "phone": phone, "address": address}

        photo_file = request.files.get("profile_photo")
        if photo_file and photo_file.filename:
            try:
                photo_url = utils.upload_file_to_storage(photo_file, "profile_photos", uid)
                update_data["profile_photo_url"] = photo_url
            except ValueError as exc:
                flash(str(exc), "danger")
                return redirect(url_for("profile"))

        db.update_user(uid, update_data)
        session["name"] = full_name
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile"))

    return render_template("profile.html", user=user_data)


# ---------------------------------------------------------------------------
# Bus pass application
# ---------------------------------------------------------------------------
@app.route("/apply", methods=["GET", "POST"])
@auth.login_required
def apply_pass():
    uid = session["uid"]
    user_data = db.get_user(uid) or {}

    if request.method == "POST":
        full_name = utils.sanitize_text(request.form.get("full_name"))
        email = session.get("email")
        phone = utils.sanitize_text(request.form.get("phone"))
        college = utils.sanitize_text(request.form.get("college"))
        course = utils.sanitize_text(request.form.get("course"))
        route = utils.sanitize_text(request.form.get("route"))
        source = utils.sanitize_text(request.form.get("source"))
        destination = utils.sanitize_text(request.form.get("destination"))
        application_type = request.form.get("application_type", "new")

        if not all([full_name, phone, college, course, route, source, destination]):
            flash("Please fill in all required fields.", "danger")
            return render_template("apply_pass.html", user=user_data)

        photo_file = request.files.get("photo")
        aadhaar_file = request.files.get("aadhaar")
        college_id_file = request.files.get("college_id")

        if not (photo_file and photo_file.filename):
            flash("Passport-size photo is required.", "danger")
            return render_template("apply_pass.html", user=user_data)
        if not (aadhaar_file and aadhaar_file.filename):
            flash("Aadhaar document is required.", "danger")
            return render_template("apply_pass.html", user=user_data)
        if not (college_id_file and college_id_file.filename):
            flash("College ID document is required.", "danger")
            return render_template("apply_pass.html", user=user_data)

        try:
            #photo_url = utils.upload_file_to_storage(photo_file, "photos", uid)
            #aadhaar_url = utils.upload_file_to_storage(aadhaar_file, "aadhaar", uid)
            #college_id_url = utils.upload_file_to_storage(college_id_file, "college_id", uid)
            photo_url = ""
            aadhaar_url = ""
            college_id_url = ""
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("apply_pass.html", user=user_data)

        application_data = {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "college": college,
            "course": course,
            "route": route,
            "source": source,
            "destination": destination,
            "photo_url": photo_url,
            "aadhaar_url": aadhaar_url,
            "college_id_url": college_id_url,
            "application_type": application_type,
        }

        app_id = db.create_application(uid, application_data)
        db.create_notification(uid, "Your bus pass application has been submitted and is pending review.", "info")
        send_application_submitted_email(email, full_name, app_id)

        flash("Application submitted successfully! You can track its status on your dashboard.", "success")
        return redirect(url_for("status", application_id=app_id))

    return render_template("apply_pass.html", user=user_data)


@app.route("/status")
@app.route("/status/<application_id>")
@auth.login_required
def status(application_id=None):
    uid = session["uid"]
    if application_id:
        application = db.get_application(application_id)
        if not application or application.get("uid") != uid:
            abort(404)
        applications = [application]
    else:
        applications = db.get_applications_by_user(uid)
        applications.sort(key=lambda a: a.get("created_at", ""), reverse=True)

    return render_template("status.html", applications=applications)


@app.route("/renew/<pass_number>", methods=["GET", "POST"])
@auth.login_required
def renew_pass(pass_number):
    uid = session["uid"]
    existing_pass = db.get_bus_pass(pass_number)
    if not existing_pass or existing_pass.get("uid") != uid:
        abort(404)

    application_data = {
        "full_name": existing_pass.get("full_name"),
        "email": session.get("email"),
        "phone": "",
        "college": existing_pass.get("college"),
        "course": "",
        "route": existing_pass.get("route"),
        "source": existing_pass.get("source"),
        "destination": existing_pass.get("destination"),
        "photo_url": existing_pass.get("photo_url", ""),
        "aadhaar_url": "",
        "college_id_url": "",
        "application_type": "renewal",
    }
    app_id = db.create_application(uid, application_data)
    db.create_notification(uid, "Your renewal request has been submitted.", "info")
    flash("Renewal request submitted for review.", "success")
    return redirect(url_for("status", application_id=app_id))


@app.route("/download/<pass_number>")
@auth.login_required
def download_pass(pass_number):
    uid = session["uid"]
    pass_data = db.get_bus_pass(pass_number)
    if not pass_data or pass_data.get("uid") != uid:
        abort(404)
    return render_template("download.html", pass_data=pass_data)


@app.route("/verify/<pass_number>")
def verify_pass(pass_number):
    pass_data = db.get_bus_pass(pass_number)
    if not pass_data:
        flash("Invalid or unknown pass number.", "danger")
        return render_template("download.html", pass_data=None, verify_mode=True)

    expired = utils.is_pass_expired(pass_data.get("expiry_date"))
    return render_template("download.html", pass_data=pass_data, verify_mode=True, expired=expired)


# ---------------------------------------------------------------------------
# Admin routes
# ---------------------------------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = utils.sanitize_text(request.form.get("email")).lower()
        password = request.form.get("password", "")

        try:
            auth_response = auth.login_user(email, password)
            uid = auth_response["localId"]

            admin_data = db.get_admin_by_email(email)
            if not admin_data:
                flash("This account does not have admin privileges.", "danger")
                return render_template("login.html", admin_mode=True)

            auth.start_admin_session(uid, email, admin_data.get("full_name", "Admin"))
            flash("Welcome to the Admin Dashboard.", "success")
            return redirect(url_for("admin_dashboard"))

        except Exception as exc:
            logger.error("Admin login failed: %s", exc)
            flash("Invalid admin credentials.", "danger")
            return render_template("login.html", admin_mode=True)

    return render_template("login.html", admin_mode=True)


@app.route("/admin/dashboard")
@auth.admin_required
def admin_dashboard():
    stats = db.get_dashboard_stats()
    recent_applications = db.get_all_applications()[:10]
    return render_template("admin_dashboard.html", stats=stats, applications=recent_applications)


@app.route("/admin/applications")
@auth.admin_required
def applications():
    status_filter = request.args.get("status")
    keyword = request.args.get("q", "").strip()

    if keyword:
        apps = db.search_applications(keyword)
    else:
        apps = db.get_all_applications(status=status_filter)

    return render_template("applications.html", applications=apps, status_filter=status_filter, keyword=keyword)


@app.route("/admin/approve/<application_id>", methods=["GET", "POST"])
@auth.admin_required
def approve(application_id):
    application = db.get_application(application_id)
    if not application:
        abort(404)

    if request.method == "POST":
        decision = request.form.get("decision")
        remarks = utils.sanitize_text(request.form.get("remarks"), max_len=500)

        if decision == "approve":
            db.update_application_status(application_id, "approved", remarks)

            pass_data = db.create_bus_pass(application_id, application["uid"], {
                "full_name": application.get("full_name"),
                "college": application.get("college"),
                "route": application.get("route"),
                "source": application.get("source"),
                "destination": application.get("destination"),
                "photo_url": application.get("photo_url"),
            })

            qr_url = generate_and_upload_qr(pass_data["pass_number"], application["uid"])
            db.update_bus_pass(pass_data["pass_number"], {"qr_code_url": qr_url})
            pass_data["qr_code_url"] = qr_url

            pdf_url = generate_and_upload_pass_pdf(pass_data)
            db.update_bus_pass(pass_data["pass_number"], {"pdf_url": pdf_url})

            db.create_notification(application["uid"], f"Your bus pass ({pass_data['pass_number']}) has been approved!", "success")
            send_application_approved_email(application.get("email"), application.get("full_name"), pass_data["pass_number"])

            flash(f"Application approved. Pass {pass_data['pass_number']} generated.", "success")

        elif decision == "reject":
            db.update_application_status(application_id, "rejected", remarks)
            db.create_notification(application["uid"], "Your bus pass application was rejected.", "danger")
            send_application_rejected_email(application.get("email"), application.get("full_name"), remarks)
            flash("Application rejected.", "info")

        return redirect(url_for("applications"))

    return render_template("approve.html", application=application)


@app.route("/admin/delete/<application_id>", methods=["POST"])
@auth.admin_required
def delete_application(application_id):
    db.delete_application(application_id)
    flash("Application deleted.", "info")
    return redirect(url_for("applications"))


@app.route("/admin/reports")
@auth.admin_required
def reports():
    stats = db.get_dashboard_stats()
    all_apps = db.get_all_applications()
    return render_template("admin_dashboard.html", stats=stats, applications=all_apps, report_mode=True)


@app.route("/admin/logout")
def admin_logout():
    auth.end_session()
    flash("Admin logged out.", "info")
    return redirect(url_for("admin_login"))


# ---------------------------------------------------------------------------
# API helpers (used by admin.js / dashboard.js for AJAX widgets)
# ---------------------------------------------------------------------------
@app.route("/api/stats")
@auth.admin_required
def api_stats():
    return jsonify(db.get_dashboard_stats())


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e):
    logger.error("Server error: %s", e)
    return render_template("500.html"), 500


@app.errorhandler(413)
def file_too_large(e):
    flash("File too large. Maximum upload size exceeded.", "danger")
    return redirect(request.referrer or url_for("index"))


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=Config.DEBUG)
