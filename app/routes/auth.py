from flask import Blueprint, current_app, jsonify, request

from ..services.auth import (
    authenticate_user,
    clear_logged_in_user,
    create_access_token,
    generate_and_send_verification_code,
    register_user,
    set_logged_in_user,
)


auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/signup/request-code")
def request_signup_code():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()

    if not username or not email:
        return jsonify({"error": "username and email are required"}), 400

    try:
        plain_code = generate_and_send_verification_code(username, email)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    response = {
        "message": "Verification code sent to email",
        "email": email,
    }
    if current_app.config["EMAIL_DELIVERY_MODE"].lower() == "console":
        response["dev_verification_code"] = plain_code
    return jsonify(response), 200


@auth_bp.post("/signup")
def signup():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    code = (data.get("code") or "").strip()

    if not all([username, email, password, code]):
        return (
            jsonify({"error": "username, email, password, and code are required"}),
            400,
        )

    try:
        user = register_user(username, email, password, code)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    set_logged_in_user(user)
    token = create_access_token(user)
    return (
        jsonify(
            {
                "message": "Signup successful",
                "token": token,
                "user": {"username": user.username, "email": user.email},
                "redirect_url": "/dashboard",
            }
        ),
        201,
    )


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    try:
        user = authenticate_user(username, password)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 401

    set_logged_in_user(user)
    token = create_access_token(user)
    return jsonify(
        {
            "message": "Login successful",
            "token": token,
            "user": {"username": user.username, "email": user.email},
            "redirect_url": "/dashboard",
        }
    )


@auth_bp.post("/logout")
def logout():
    clear_logged_in_user()
    return jsonify({"message": "Logged out", "redirect_url": "/login-page"})
