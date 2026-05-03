from datetime import timedelta

from flask import Flask

from .config import Config
from .extensions import db
from .routes.auth import auth_bp
from .routes.dashboard import dashboard_bp
from .routes.market import market_bp
from .routes.watchlist import watchlist_bp
from .services.market_data import migrate_price_table_if_needed


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.permanent_session_lifetime = timedelta(
        minutes=app.config["PERMANENT_SESSION_LIFETIME_MINUTES"]
    )

    db.init_app(app)

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(market_bp)
    app.register_blueprint(watchlist_bp)

    with app.app_context():
        from . import models

        db.create_all()
        migrate_price_table_if_needed()

    return app
