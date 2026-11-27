from flask import Blueprint, jsonify, request
from app.models import db, Product, InventoryTransaction, PurchaseOrder, PurchaseOrderItem, Supplier
from app.services.inventory_service import adjust_product_stock, InsufficientStockError
from app.services.alert_service import sync_alerts_for_product
from app.utils.auth import auth_required
from app.utils.validators import parse_positive_int

inventory_bp = Blueprint("inventory", __name__, url_prefix="/api/inventory")


@inventory_bp.route("", methods=["GET"])
@auth_required
def get_inventory_overview(user):
    products = Product.query.filter_by(user_id=user.id).order_by(Product.current_stock.asc()).all()
    total_units = sum(p.current_stock for p in products)
    total_cost_val = sum(p.current_stock * p.purchase_price for p in products)
    total_retail_val = sum(p.current_stock * p.selling_price for p in products)
    return jsonify({
        "summary": {
            "total_products": len(products),
            "total_units": total_units,
            "total_cost_value": round(total_cost_val, 2),
            "total_retail_value": round(total_retail_val, 2),
            "low_stock_count": sum(1 for p in products if 0 < p.current_stock <= p.min_stock_threshold),
            "out_of_stock_count": sum(1 for p in products if p.current_stock <= 0),
        },
        "items": [p.to_dict() for p in products],
    }), 200


@inventory_bp.route("/stock-in", methods=["POST"])
@auth_required
def stock_in(user):
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    qty, err = parse_positive_int(data.get("quantity"), "quantity")
    if err:
        return jsonify({"error": err}), 400

    try:
        product, tx = adjust_product_stock(
            user_id=user.id,
            product_id=product_id,
            quantity_delta=qty,
            transaction_type="stock_in",
            notes=(data.get("notes") or "Manual stock-in").strip(),
            unit_cost=data.get("unit_cost"),
        )
        db.session.commit()
        return jsonify({"product": product.to_dict(), "transaction": tx.to_dict()}), 200
    except ValueError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 404


@inventory_bp.route("/stock-out", methods=["POST"])
@auth_required
def stock_out(user):
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    qty, err = parse_positive_int(data.get("quantity"), "quantity")
    if err:
        return jsonify({"error": err}), 400

    try:
        product, tx = adjust_product_stock(
            user_id=user.id,
            product_id=product_id,
            quantity_delta=-qty,
            transaction_type="stock_out",
            notes=(data.get("notes") or "Manual stock-out").strip(),
        )
        db.session.commit()
        return jsonify({"product": product.to_dict(), "transaction": tx.to_dict()}), 200
    except InsufficientStockError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400
    except ValueError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 404


@inventory_bp.route("/transactions", methods=["GET"])
@auth_required
def list_transactions(user):
    product_id = request.args.get("product_id")
    tx_type = request.args.get("type")
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))

    query = InventoryTransaction.query.filter_by(user_id=user.id)
    if product_id:
        try:
            query = query.filter(InventoryTransaction.product_id == int(product_id))
        except ValueError:
            pass
    if tx_type:
        query = query.filter(InventoryTransaction.transaction_type == tx_type)

    paginated = query.order_by(InventoryTransaction.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        "transactions": [t.to_dict() for t in paginated.items],
        "pagination": {
            "page": paginated.page,
            "per_page": paginated.per_page,
            "total": paginated.total,
            "pages": paginated.pages,
        },
    }), 200


@inventory_bp.route("/purchase-orders", methods=["GET"])
@auth_required
def list_purchase_orders(user):
    orders = PurchaseOrder.query.filter_by(user_id=user.id).order_by(PurchaseOrder.created_at.desc()).all()
    return jsonify({"purchase_orders": [o.to_dict() for o in orders]}), 200


@inventory_bp.route("/purchase-orders", methods=["POST"])
@auth_required
def create_purchase_order(user):
    data = request.get_json(silent=True) or {}
    supplier_id = data.get("supplier_id")
    items = data.get("items") or []
    if not items:
        return jsonify({"error": "Purchase order requires at least one item"}), 400

    if supplier_id:
        sup = Supplier.query.filter_by(id=supplier_id, user_id=user.id).first()
        if not sup:
            return jsonify({"error": "Supplier not found"}), 404

    count = PurchaseOrder.query.filter_by(user_id=user.id).count()
    po = PurchaseOrder(
        user_id=user.id,
        po_number=f"PO-{1000 + count + 1}",
        supplier_id=supplier_id,
        status=data.get("status", "ordered"),
        notes=data.get("notes"),
    )
    db.session.add(po)
    db.session.flush()

    total_cost = 0.0
    for row in items:
        product = Product.query.filter_by(id=row.get("product_id"), user_id=user.id).first()
        if not product:
            db.session.rollback()
            return jsonify({"error": f"Product {row.get('product_id')} not found"}), 404
        qty, err = parse_positive_int(row.get("quantity"), "quantity")
        if err:
            db.session.rollback()
            return jsonify({"error": err}), 400
        unit_cost = float(row.get("unit_cost", product.purchase_price))
        sub = round(qty * unit_cost, 2)
        total_cost += sub
        db.session.add(PurchaseOrderItem(
            purchase_order_id=po.id,
            product_id=product.id,
            quantity=qty,
            unit_cost=unit_cost,
            subtotal=sub,
        ))

    po.total_cost = round(total_cost, 2)
    db.session.commit()
    return jsonify({"purchase_order": po.to_dict()}), 201


@inventory_bp.route("/purchase-orders/<int:po_id>/receive", methods=["PUT"])
@auth_required
def receive_purchase_order(user, po_id):
    po = PurchaseOrder.query.filter_by(id=po_id, user_id=user.id).first()
    if not po:
        return jsonify({"error": "Purchase order not found"}), 404
    if po.status == "received":
        return jsonify({"error": "Purchase order already received"}), 400

    for item in po.items:
        adjust_product_stock(
            user_id=user.id,
            product_id=item.product_id,
            quantity_delta=item.quantity,
            transaction_type="purchase",
            notes=f"Received {po.po_number}",
            unit_cost=item.unit_cost,
            reference_type="purchase_order",
            reference_id=po.id,
        )
        sync_alerts_for_product(item.product_rel)

    po.status = "received"
    db.session.commit()
    return jsonify({"purchase_order": po.to_dict()}), 200
