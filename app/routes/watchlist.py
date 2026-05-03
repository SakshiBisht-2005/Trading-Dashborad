from flask import Blueprint, g, jsonify, request

from ..extensions import db
from ..models import Asset, Watchlist
from ..services.auth import auth_required
from ..services.market_data import get_or_create_asset, get_watchlist_snapshot


watchlist_bp = Blueprint("watchlist", __name__)


@watchlist_bp.post("/watchlist")
@auth_required
def add_watchlist_item():
    data = request.get_json(silent=True) or {}
    symbol = (data.get("symbol") or "").strip().upper()
    if not symbol:
        return jsonify({"error": "symbol is required"}), 400

    asset = get_or_create_asset(symbol)
    existing = Watchlist.query.filter_by(user_id=g.current_user.id, asset_id=asset.id).first()
    if existing:
        return jsonify({"message": "Asset already in watchlist", "symbol": symbol}), 200

    item = Watchlist(user_id=g.current_user.id, asset_id=asset.id)
    db.session.add(item)
    db.session.commit()
    return jsonify({"message": "Asset added to watchlist", "symbol": symbol}), 201


@watchlist_bp.get("/watchlist")
@auth_required
def get_watchlist():
    assets = (
        Asset.query.join(Watchlist, Watchlist.asset_id == Asset.id)
        .filter(Watchlist.user_id == g.current_user.id)
        .order_by(Asset.symbol.asc())
        .all()
    )
    return jsonify(get_watchlist_snapshot(assets))


@watchlist_bp.delete("/watchlist/<symbol>")
@auth_required
def remove_watchlist_item(symbol):
    asset = Asset.query.filter_by(symbol=symbol.upper()).first()
    if not asset:
        return jsonify({"error": "Asset not found"}), 404

    item = Watchlist.query.filter_by(user_id=g.current_user.id, asset_id=asset.id).first()
    if not item:
        return jsonify({"error": "Asset not in watchlist"}), 404

    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Asset removed from watchlist", "symbol": asset.symbol})
