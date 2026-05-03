import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///trading_dashboard_dev.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    BINANCE_API_BASE_URL = os.getenv("BINANCE_API_BASE_URL", "https://api.binance.com")
    EMAIL_SENDER = os.getenv("EMAIL_SENDER", "noreply@example.com")
    EMAIL_DELIVERY_MODE = os.getenv("EMAIL_DELIVERY_MODE", "console")
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
    TOKEN_MAX_AGE_SECONDS = int(os.getenv("TOKEN_MAX_AGE_SECONDS", "86400"))
    VERIFICATION_CODE_TTL_MINUTES = int(
        os.getenv("VERIFICATION_CODE_TTL_MINUTES", "10")
    )
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME_MINUTES = int(
        os.getenv("PERMANENT_SESSION_LIFETIME_MINUTES", "480")
    )
