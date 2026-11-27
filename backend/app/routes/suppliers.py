from flask import Blueprint, jsonify, request
from app.models import db, Supplier, PurchaseOrder
from app.utils.auth import auth_required
from app.utils.validators import validate_email_address, parse_positive_int

suppliers_bp = Blueprint("suppliers", __name__, url_prefix="/api/suppliers")


@suppliers_bp.route("", methods=["GET"])
@auth_required
def list_suppliers(user):
    suppliers = Supplier.query.filter_by(user_id=user.id).order_by(Supplier.company_name.asc()).all()
    return jsonify({
        "suppliers": [s.to_dict(include_products=True) for s in suppliers]
    }), 200


@suppliers_bp.route("", methods=["POST"])
@auth_required
def create_supplier(user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    company_name = (data.get("company_name") or "").strip()
    email_raw = data.get("email") or ""

    if not name or not company_name:
        return jsonify({"error": "Supplier name and company name are required"}), 400

    email, err = validate_email_address(email_raw)
    if err:
        return jsonify({"error": f"Invalid email: {err}"}), 400

    lead_time, err = parse_positive_int(data.get("lead_time_days", 5), "lead_time_days")
    if err:
        return jsonify({"error": err}), 400

    supplier = Supplier(
        user_id=user.id,
        name=name,
        company_name=company_name,
        email=email,
        phone=(data.get("phone") or "").strip(),
        address=(data.get("address") or "").strip(),
        lead_time_days=lead_time,
    )
    db.session.add(supplier)
    db.session.commit()
    return jsonify({"supplier": supplier.to_dict(include_products=True)}), 201


@suppliers_bp.route("/<int:supplier_id>", methods=["GET"])
@auth_required
def get_supplier(user, supplier_id):
    supplier = Supplier.query.filter_by(id=supplier_id, user_id=user.id).first()
    if not supplier:
        return jsonify({"error": "Supplier not found"}), 404
    pos = (
        PurchaseOrder.query.filter_by(user_id=user.id, supplier_id=supplier.id)
        .order_by(PurchaseOrder.created_at.desc())
        .all()
    )
    return jsonify({
        "supplier": supplier.to_dict(include_products=True),
        "purchase_orders": [p.to_dict() for p in pos],
    }), 200


@suppliers_bp.route("/<int:supplier_id>", methods=["PUT"])
@auth_required
def update_supplier(user, supplier_id):
    supplier = Supplier.query.filter_by(id=supplier_id, user_id=user.id).first()
    if not supplier:
        return jsonify({"error": "Supplier not found"}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data and data["name"]:
        supplier.name = data["name"].strip()
    if "company_name" in data and data["company_name"]:
        supplier.company_name = data["company_name"].strip()
    if "email" in data and data["email"]:
        email, err = validate_email_address(data["email"])
        if err:
            return jsonify({"error": f"Invalid email: {err}"}), 400
        supplier.email = email
    if "phone" in data:
        supplier.phone = (data["phone"] or "").strip()
    if "address" in data:
        supplier.address = (data["address"] or "").strip()
    if "lead_time_days" in data:
        lt, err = parse_positive_int(data["lead_time_days"], "lead_time_days")
        if err:
            return jsonify({"error": err}), 400
        supplier.lead_time_days = lt

    db.session.commit()
    return jsonify({"supplier": supplier.to_dict(include_products=True)}), 200


@suppliers_bp.route("/<int:supplier_id>", methods=["DELETE"])
@auth_required
def delete_supplier(user, supplier_id):
    supplier = Supplier.query.filter_by(id=supplier_id, user_id=user.id).first()
    if not supplier:
        return jsonify({"error": "Supplier not found"}), 404
    db.session.delete(supplier)
    db.session.commit()
    return jsonify({"message": "Supplier deleted"}), 200
