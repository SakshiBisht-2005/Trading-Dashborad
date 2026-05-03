import random
import re
from datetime import datetime, timedelta
from functools import wraps

from flask import current_app, g, jsonify, redirect, request, session, url_for
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import EmailVerificationCode, User
from .emailer import send_verification_email


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


def create_access_token(user):
    return _serializer().dumps({"user_id": user.id})


def decode_access_token(token):
    try:
        payload = _serializer().loads(
            token, max_age=current_app.config["TOKEN_MAX_AGE_SECONDS"]
        )
        return payload
    except SignatureExpired as exc:
        raise ValueError("Token expired") from exc
    except BadSignature as exc:
        raise ValueError("Invalid token") from exc


def generate_and_send_verification_code(username, email):
    validate_username(username)
    validate_email(email)

    existing_user = User.query.filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing_user:
        raise ValueError("Username or email already registered")

    plain_code = f"{random.randint(0, 999999):06d}"
    expires_at = datetime.utcnow() + timedelta(
        minutes=current_app.config["VERIFICATION_CODE_TTL_MINUTES"]
    )

    EmailVerificationCode.query.filter_by(email=email, used=False).delete()
    record = EmailVerificationCode(
        username=username,
        email=email,
        code_hash=generate_password_hash(plain_code),
        expires_at=expires_at,
        used=False,
    )
    db.session.add(record)
    db.session.commit()

    send_verification_email(email, plain_code)
    return plain_code


def register_user(username, email, password, verification_code):
    validate_username(username)
    validate_email(email)
    validate_password(password)

    pending = (
        EmailVerificationCode.query.filter_by(username=username, email=email, used=False)
        .order_by(EmailVerificationCode.created_at.desc())
        .first()
    )
    if not pending:
        raise ValueError("No active verification request found")

    if pending.expires_at < datetime.utcnow():
        raise ValueError("Verification code expired")

    if not check_password_hash(pending.code_hash, verification_code):
        raise ValueError("Invalid verification code")

    existing_user = User.query.filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing_user:
        raise ValueError("Username or email already registered")

    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        email_verified=True,
    )
    pending.used = True
    db.session.add(user)
    db.session.commit()
    return user


def authenticate_user(username, password):
    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash, password):
        raise ValueError("Invalid username or password")
    return user


def validate_username(username):
    username = (username or "").strip()
    if len(username) < 3 or len(username) > 30:
        raise ValueError("Username must be between 3 and 30 characters")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", username):
        raise ValueError(
            "Username can contain letters, numbers, dot, underscore, and dash only"
        )


def validate_email(email):
    email = (email or "").strip().lower()
    if not EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Enter a valid email address")


def validate_password(password):
    password = password or ""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include at least one lowercase letter")
    if not re.search(r"\d", password):
        raise ValueError("Password must include at least one number")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise ValueError("Password must include at least one special character")


def set_logged_in_user(user):
    session.permanent = True
    session["user_id"] = user.id
    session["username"] = user.username


def clear_logged_in_user():
    session.pop("user_id", None)
    session.pop("username", None)


def get_logged_in_user():
    session_user_id = session.get("user_id")
    if not session_user_id:
        return None
    return User.query.get(session_user_id)


def _resolve_request_user():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        payload = decode_access_token(token)
        user = User.query.get(payload["user_id"])
        if not user:
            raise ValueError("User not found")
        return user

    session_user_id = session.get("user_id")
    if session_user_id:
        user = get_logged_in_user()
        if user:
            return user

    raise ValueError("Authentication required")


def auth_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        try:
            user = _resolve_request_user()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 401

        g.current_user = user
        return view_func(*args, **kwargs)

    return wrapped


def page_login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        session_user_id = session.get("user_id")
        if not session_user_id:
            return redirect(url_for("dashboard.login_page"))

        user = User.query.get(session_user_id)
        if not user:
            clear_logged_in_user()
            return redirect(url_for("dashboard.login_page"))

        g.current_user = user
        return view_func(*args, **kwargs)

    return wrapped
