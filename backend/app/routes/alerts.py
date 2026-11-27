from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from app.models import db, StockAlert
from app.services.alert_service import sync_all_alerts_for_user
from app.utils.auth import auth_required

alerts_bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")


@alerts_bp.route("", methods=["GET"])
@auth_required
def list_alerts(user):
    include_resolved = request.args.get("include_resolved", "false").lower() == "true"
    alert_type = request.args.get("alert_type")

    if request.args.get("refresh", "false").lower() == "true":
        sync_all_alerts_for_user(user.id)

    query = StockAlert.query.filter_by(user_id=user.id)
    if not include_resolved:
        query = query.filter_by(is_resolved=False)
    if alert_type:
        query = query.filter_by(alert_type=alert_type)

    alerts = query.order_by(StockAlert.is_resolved.asc(), StockAlert.created_at.desc()).all()
    return jsonify({
        "alerts": [a.to_dict() for a in alerts],
        "unresolved_count": StockAlert.query.filter_by(user_id=user.id, is_resolved=False).count(),
    }), 200


@alerts_bp.route("/<int:alert_id>/resolve", methods=["PUT"])
@auth_required
def resolve_alert(user, alert_id):
    alert = StockAlert.query.filter_by(id=alert_id, user_id=user.id).first()
    if not alert:
        return jsonify({"error": "Alert not found"}), 404

    alert.is_resolved = True
    alert.resolved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()
    return jsonify({"alert": alert.to_dict()}), 200
