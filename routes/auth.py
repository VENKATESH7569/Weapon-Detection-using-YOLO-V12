from flask import Blueprint, request, session, redirect, url_for, render_template, flash
import hashlib
from database import create_user, get_user_by_email, get_user_by_username

auth_bp = Blueprint("auth", __name__)


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not email or not password:
            flash("All fields are required.")
            return render_template("signup.html")

        if get_user_by_email(email):
            flash("Email already registered.")
            return render_template("signup.html")

        if get_user_by_username(username):
            flash("Username already taken.")
            return render_template("signup.html")

        create_user(username, email, hash_password(password))
        flash("Account created. Please log in.")
        return redirect(url_for("auth.login"))

    return render_template("signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        user = get_user_by_email(email)

        if not user or user["password"] != hash_password(password):
            flash("Invalid email or password.")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return redirect(url_for("detection.dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))