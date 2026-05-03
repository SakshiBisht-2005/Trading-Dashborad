from flask import Blueprint, redirect, render_template, url_for

from ..services.auth import get_logged_in_user, page_login_required


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/")
def home():
    return render_template("home.html", current_user=get_logged_in_user())


@dashboard_bp.get("/request-code")
def request_code_page():
    if get_logged_in_user():
        return redirect(url_for("dashboard.dashboard_page"))
    return render_template("request_code.html")


@dashboard_bp.get("/signup-page")
def signup_page():
    if get_logged_in_user():
        return redirect(url_for("dashboard.dashboard_page"))
    return render_template("signup.html")


@dashboard_bp.get("/login-page")
def login_page():
    if get_logged_in_user():
        return redirect(url_for("dashboard.dashboard_page"))
    return render_template("login.html")


@dashboard_bp.get("/dashboard")
@page_login_required
def dashboard_page():
    return render_template("dashboard.html", current_user=get_logged_in_user())
