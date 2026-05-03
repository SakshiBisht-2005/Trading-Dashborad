from datetime import datetime
from decimal import Decimal

from .extensions import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class User(TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email_verified = db.Column(db.Boolean, default=True, nullable=False)

    watchlist_items = db.relationship(
        "Watchlist", back_populates="user", cascade="all, delete-orphan"
    )


class Asset(TimestampMixin, db.Model):
    __tablename__ = "assets"

    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(30), unique=True, nullable=False, index=True)
    base_asset = db.Column(db.String(20), nullable=True)
    quote_asset = db.Column(db.String(20), nullable=True)

    prices = db.relationship("Price", back_populates="asset", cascade="all, delete-orphan")
    watchlist_items = db.relationship(
        "Watchlist", back_populates="asset", cascade="all, delete-orphan"
    )


class Price(TimestampMixin, db.Model):
    __tablename__ = "prices"
    __table_args__ = (
        db.UniqueConstraint(
            "asset_id",
            "captured_at",
            "interval",
            "source",
            name="uq_prices_asset_captured_interval_source",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(db.Integer, db.ForeignKey("assets.id"), nullable=False, index=True)
    price = db.Column(db.Numeric(20, 8), nullable=False)
    open_price = db.Column(db.Numeric(20, 8), nullable=True)
    high_price = db.Column(db.Numeric(20, 8), nullable=True)
    low_price = db.Column(db.Numeric(20, 8), nullable=True)
    close_price = db.Column(db.Numeric(20, 8), nullable=True)
    volume = db.Column(db.Numeric(24, 8), nullable=True)
    interval = db.Column(db.String(20), nullable=False, default="spot")
    source = db.Column(db.String(50), nullable=False, default="binance")
    captured_at = db.Column(db.DateTime, nullable=False, index=True)

    asset = db.relationship("Asset", back_populates="prices")

    def as_dict(self):
        def decimal_to_string(value):
            if value is None:
                return None
            if isinstance(value, Decimal):
                return str(value)
            return str(value)

        return {
            "symbol": self.asset.symbol if self.asset else None,
            "price": decimal_to_string(self.price),
            "open_price": decimal_to_string(self.open_price),
            "high_price": decimal_to_string(self.high_price),
            "low_price": decimal_to_string(self.low_price),
            "close_price": decimal_to_string(self.close_price),
            "volume": decimal_to_string(self.volume),
            "interval": self.interval,
            "source": self.source,
            "captured_at": self.captured_at.isoformat(),
        }


class Watchlist(TimestampMixin, db.Model):
    __tablename__ = "watchlist"
    __table_args__ = (
        db.UniqueConstraint("user_id", "asset_id", name="uq_watchlist_user_asset"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    asset_id = db.Column(db.Integer, db.ForeignKey("assets.id"), nullable=False, index=True)

    user = db.relationship("User", back_populates="watchlist_items")
    asset = db.relationship("Asset", back_populates="watchlist_items")


class EmailVerificationCode(TimestampMixin, db.Model):
    __tablename__ = "email_verification_codes"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, index=True)
    email = db.Column(db.String(255), nullable=False, index=True)
    code_hash = db.Column(db.String(255), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False, nullable=False)
