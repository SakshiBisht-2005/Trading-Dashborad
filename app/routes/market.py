import requests
from flask import Blueprint, jsonify, request

from ..models import Asset, Price
from ..services.auth import auth_required
from ..services.market_data import fetch_latest_price, sync_price_history


market_bp = Blueprint("market", __name__)


@market_bp.get("/price/<symbol>")
@auth_required
def latest_price(symbol):
    try:
        price = fetch_latest_price(symbol)
    except requests.RequestException as exc:
        return jsonify({"error": "Failed to fetch live price", "details": str(exc)}), 502

    return jsonify(price.as_dict())


@market_bp.get("/history/<symbol>")
@auth_required
def price_history(symbol):
    interval = request.args.get("interval", "1h")
    try:
        limit = min(int(request.args.get("limit", 50)), 500)
    except ValueError:
        return jsonify({"error": "limit must be an integer"}), 400

    try:
        sync_price_history(symbol, interval=interval, limit=limit)
    except requests.RequestException as exc:
        return jsonify({"error": "Failed to fetch price history", "details": str(exc)}), 502

    records = (
        Price.query.join(Price.asset)
        .filter(Asset.symbol == symbol.upper())
        .filter(Price.interval == interval)
        .order_by(Price.captured_at.desc())
        .limit(limit)
        .all()
    )
    return jsonify([record.as_dict() for record in reversed(records)])
