from flask import Blueprint, jsonify, request
from app.models import Forecast, Product
from app.ml.forecaster import generate_product_forecast
from app.services.alert_service import sync_alerts_for_product
from app.utils.auth import auth_required
from app.utils.rate_limiter import rate_limit

forecast_bp = Blueprint("forecast", __name__, url_prefix="/api/forecast")


@forecast_bp.route("/generate", methods=["POST"])
@auth_required
@rate_limit(30)
def generate_forecast(user):
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    horizon_days = int(data.get("horizon_days", 30))
    horizon_days = max(7, min(60, horizon_days))

    if data.get("all_products"):
        products = Product.query.filter_by(user_id=user.id).all()
        results = []
        for p in products:
            fc = generate_product_forecast(user.id, p.id, horizon_days=horizon_days)
            sync_alerts_for_product(p)
            results.append(fc.to_dict())
        return jsonify({"forecasts": results, "count": len(results)}), 201

    if not product_id:
        return jsonify({"error": "product_id or all_products=true is required"}), 400

    product = Product.query.filter_by(id=product_id, user_id=user.id).first()
    if not product:
        return jsonify({"error": "Product not found"}), 404

    fc = generate_product_forecast(user.id, product.id, horizon_days=horizon_days)
    sync_alerts_for_product(product)
    return jsonify({"forecast": fc.to_dict()}), 201


@forecast_bp.route("", methods=["GET"])
@auth_required
def list_latest_forecasts(user):
    # Latest forecast per product
    subq = (
        Forecast.query.with_entities(
            Forecast.product_id,
            Forecast.user_id,
        )
        .filter_by(user_id=user.id)
        .distinct()
        .all()
    )
    latest = []
    for prod_id, _ in subq:
        fc = (
            Forecast.query.filter_by(user_id=user.id, product_id=prod_id)
            .order_by(Forecast.generated_at.desc())
            .first()
        )
        if fc:
            latest.append(fc.to_dict())

    latest.sort(key=lambda x: x["predicted_30d_demand"], reverse=True)
    return jsonify({"forecasts": latest}), 200


@forecast_bp.route("/<int:product_id>", methods=["GET"])
@auth_required
def get_product_forecast(user, product_id):
    product = Product.query.filter_by(id=product_id, user_id=user.id).first()
    if not product:
        return jsonify({"error": "Product not found"}), 404

    fc = (
        Forecast.query.filter_by(user_id=user.id, product_id=product.id)
        .order_by(Forecast.generated_at.desc())
        .first()
    )
    if not fc:
        fc = generate_product_forecast(user.id, product.id, horizon_days=30)

    return jsonify({"forecast": fc.to_dict()}), 200
