
import os
import secrets
from datetime import timedelta

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from dotenv import load_dotenv
from werkzeug.security import check_password_hash

from database import connect_db, init_db


load_dotenv()

app = Flask(__name__)

app.secret_key = os.environ["SECRET_KEY"]

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2)
)

init_db()


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


def valid_csrf():
    token = request.form.get("csrf_token", "")
    expected = session.get("csrf_token", "")
    return bool(expected) and secrets.compare_digest(token, expected)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/submit-request", methods=["POST"])
def submit_request():
    name = request.form.get("customer_name", "").strip()
    contact = request.form.get("contact", "").strip()
    service = request.form.get("service_type", "").strip()
    description = request.form.get("description", "").strip()

    if not all([name, contact, service, description]):
        flash("من فضلك أكمل جميع البيانات.")
        return redirect(url_for("home"))

    if any(len(value) > limit for value, limit in [
        (name, 100),
        (contact, 100),
        (service, 80),
        (description, 2000)
    ]):
        flash("بعض البيانات أطول من الحد المسموح.")
        return redirect(url_for("home"))

    with connect_db() as db:
        db.execute("""
            INSERT INTO service_requests
            (customer_name, contact, service_type, description)
            VALUES (?, ?, ?, ?)
        """, (name, contact, service, description))

    flash("تم استلام طلبك بنجاح!")
    return redirect(url_for("home"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        stored_hash = os.environ.get("ADMIN_PASSWORD_HASH", "")

        if stored_hash and check_password_hash(stored_hash, password):
            session.clear()
            session["is_admin"] = True
            session.permanent = True
            csrf_token()
            return redirect(url_for("admin_dashboard"))

        flash("كلمة المرور غير صحيحة.")

    return render_template("admin_login.html")


@app.route("/admin")
def admin_dashboard():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    with connect_db() as db:
        requests = db.execute("""
            SELECT * FROM service_requests
            ORDER BY created_at DESC
        """).fetchall()

    return render_template(
        "admin.html",
        requests=requests
    )


@app.route("/admin/complete/<int:request_id>", methods=["POST"])
def complete_request(request_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    if not valid_csrf():
        return "Invalid CSRF token", 400

    with connect_db() as db:
        result = db.execute("""
            UPDATE service_requests
            SET status = ?
            WHERE id = ?
        """, ("completed", request_id))

    if result.rowcount:
        flash("تم إنجاز الطلب بنجاح!")
    else:
        flash("الطلب غير موجود.")

    return redirect(url_for("admin_dashboard"))


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    if not valid_csrf():
        return "Invalid CSRF token", 400

    session.clear()
    return redirect(url_for("admin_login"))


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )

