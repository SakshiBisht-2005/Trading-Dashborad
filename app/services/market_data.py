from datetime import datetime
from decimal import Decimal

import requests
from flask import current_app
from sqlalchemy import inspect, text

from ..extensions import db
from ..models import Asset, Price


def _normalize_symbol(symbol):
    return symbol.upper().strip()


def get_or_create_asset(symbol):
    symbol = _normalize_symbol(symbol)
    asset = Asset.query.filter_by(symbol=symbol).first()
    if asset:
        return asset

    base_asset = None
    quote_asset = None
    common_quotes = ["USDT", "BUSD", "BTC", "ETH", "FDUSD", "USDC"]
    for quote in common_quotes:
        if symbol.endswith(quote) and len(symbol) > len(quote):
            base_asset = symbol[: -len(quote)]
            quote_asset = quote
            break

    asset = Asset(symbol=symbol, base_asset=base_asset, quote_asset=quote_asset)
    db.session.add(asset)
    db.session.flush()
    return asset


def fetch_latest_price(symbol):
    symbol = _normalize_symbol(symbol)
    response = requests.get(
        f"{current_app.config['BINANCE_API_BASE_URL']}/api/v3/ticker/price",
        params={"symbol": symbol},
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()

    asset = get_or_create_asset(symbol)
    price = Price(
        asset=asset,
        price=Decimal(payload["price"]),
        interval="spot",
        source="binance-live",
        captured_at=datetime.utcnow(),
    )
    db.session.add(price)
    db.session.commit()
    return price


def sync_price_history(symbol, interval="1h", limit=50):
    symbol = _normalize_symbol(symbol)
    response = requests.get(
        f"{current_app.config['BINANCE_API_BASE_URL']}/api/v3/klines",
        params={"symbol": symbol, "interval": interval, "limit": limit},
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()

    asset = get_or_create_asset(symbol)
    records = []

    for candle in payload:
        captured_at = datetime.utcfromtimestamp(candle[0] / 1000)
        existing = Price.query.filter_by(
            asset_id=asset.id,
            captured_at=captured_at,
            interval=interval,
            source="binance-klines",
        ).first()
        if existing:
            existing.price = Decimal(candle[4])
            existing.open_price = Decimal(candle[1])
            existing.high_price = Decimal(candle[2])
            existing.low_price = Decimal(candle[3])
            existing.close_price = Decimal(candle[4])
            existing.volume = Decimal(candle[5])
            records.append(existing)
            continue

        record = Price(
            asset=asset,
            price=Decimal(candle[4]),
            open_price=Decimal(candle[1]),
            high_price=Decimal(candle[2]),
            low_price=Decimal(candle[3]),
            close_price=Decimal(candle[4]),
            volume=Decimal(candle[5]),
            interval=interval,
            source="binance-klines",
            captured_at=captured_at,
        )
        db.session.add(record)
        records.append(record)

    db.session.commit()
    return records


def migrate_price_table_if_needed():
    engine = db.engine
    if engine is None:
        return

    with engine.begin() as connection:
        inspector = inspect(connection)
        unique_constraints = inspector.get_unique_constraints("prices")
        names = {constraint.get("name") for constraint in unique_constraints}
        if "uq_prices_asset_captured_interval_source" in names:
            return

        if engine.dialect.name == "sqlite":
            connection.execute(
                text(
                    """
                    CREATE TABLE prices_new (
                        id INTEGER NOT NULL PRIMARY KEY,
                        asset_id INTEGER NOT NULL,
                        price NUMERIC(20, 8) NOT NULL,
                        open_price NUMERIC(20, 8),
                        high_price NUMERIC(20, 8),
                        low_price NUMERIC(20, 8),
                        close_price NUMERIC(20, 8),
                        volume NUMERIC(24, 8),
                        interval VARCHAR(20) NOT NULL DEFAULT 'spot',
                        source VARCHAR(50) NOT NULL DEFAULT 'binance',
                        captured_at DATETIME NOT NULL,
                        created_at DATETIME NOT NULL,
                        updated_at DATETIME NOT NULL,
                        CONSTRAINT uq_prices_asset_captured_interval_source
                            UNIQUE (asset_id, captured_at, interval, source),
                        FOREIGN KEY(asset_id) REFERENCES assets (id)
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    INSERT OR IGNORE INTO prices_new
                    (id, asset_id, price, open_price, high_price, low_price, close_price, volume, interval, source, captured_at, created_at, updated_at)
                    SELECT
                        id,
                        asset_id,
                        price,
                        open_price,
                        high_price,
                        low_price,
                        close_price,
                        volume,
                        COALESCE(interval, 'spot'),
                        COALESCE(source, 'binance'),
                        captured_at,
                        created_at,
                        updated_at
                    FROM prices
                    """
                )
            )
            connection.execute(text("DROP TABLE prices"))
            connection.execute(text("ALTER TABLE prices_new RENAME TO prices"))
            connection.execute(text("CREATE INDEX ix_prices_asset_id ON prices (asset_id)"))
            connection.execute(text("CREATE INDEX ix_prices_captured_at ON prices (captured_at)"))


def get_watchlist_snapshot(assets):
    snapshot = []
    for asset in assets:
        latest = (
            Price.query.filter_by(asset_id=asset.id)
            .order_by(Price.captured_at.desc())
            .first()
        )
        snapshot.append(
            {
                "symbol": asset.symbol,
                "base_asset": asset.base_asset,
                "quote_asset": asset.quote_asset,
                "latest_price": str(latest.price) if latest else None,
                "last_updated": latest.captured_at.isoformat() if latest else None,
            }
        )
    return snapshot
