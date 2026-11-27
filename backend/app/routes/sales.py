import csv
import io
from datetime import datetime
from flask import Blueprint, Response, jsonify, request
from app.models import db, Sale
from app.services.inventory_service import create_sale_transaction, InsufficientStockError
from app.utils.auth import auth_required

sales_bp = Blueprint("sales", __name__, url_prefix="/api/sales")


@sales_bp.route("", methods=["GET"])
@auth_required
def list_sales(user):
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))

    query = Sale.query.filter_by(user_id=user.id)
    if start_date:
        try:
            sd = datetime.fromisoformat(start_date[:10])
            query = query.filter(Sale.sale_date >= sd)
        except ValueError:
            pass
    if end_date:
        try:
            ed = datetime.fromisoformat(end_date[:10]).replace(hour=23, minute=59, second=59)
            query = query.filter(Sale.sale_date <= ed)
        except ValueError:
            pass

    paginated = query.order_by(Sale.sale_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        "sales": [s.to_dict() for s in paginated.items],
        "pagination": {
            "page": paginated.page,
            "per_page": paginated.per_page,
            "total": paginated.total,
            "pages": paginated.pages,
        },
    }), 200


@sales_bp.route("", methods=["POST"])
@auth_required
def record_sale(user):
    data = request.get_json(silent=True) or {}
    items = data.get("items") or []
    customer_name = data.get("customer_name") or "Walk-in Customer"
    customer_email = data.get("customer_email")
    notes = data.get("notes")

    try:
        sale = create_sale_transaction(
            user_id=user.id,
            items_payload=items,
            customer_name=customer_name,
            customer_email=customer_email,
            notes=notes,
        )
        return jsonify({"sale": sale.to_dict()}), 201
    except InsufficientStockError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400
    except ValueError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@sales_bp.route("/<int:sale_id>", methods=["GET"])
@auth_required
def get_sale(user, sale_id):
    sale = Sale.query.filter_by(id=sale_id, user_id=user.id).first()
    if not sale:
        return jsonify({"error": "Sale not found"}), 404
    return jsonify({"sale": sale.to_dict(include_items=True)}), 200


@sales_bp.route("/export", methods=["GET"])
@auth_required
def export_sales_csv(user):
    sales = Sale.query.filter_by(user_id=user.id).order_by(Sale.sale_date.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Sale Number", "Date", "Customer", "Items Count", "Total Amount", "Total Cost", "Profit", "Status"])
    for s in sales:
        d = s.to_dict(include_items=False)
        writer.writerow([
            d["sale_number"], d["sale_date"], d["customer_name"],
            d["item_count"], d["total_amount"], d["total_cost"], d["profit"], d["status"]
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=stockpilot_sales.csv"},
    )
