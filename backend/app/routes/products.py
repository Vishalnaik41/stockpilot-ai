import csv
import io
from flask import Blueprint, Response, jsonify, request
from sqlalchemy import or_
from app.models import db, Product, Category, Supplier, InventoryTransaction
from app.services.alert_service import sync_alerts_for_product
from app.utils.auth import auth_required
from app.utils.validators import parse_non_negative_float, parse_positive_int

products_bp = Blueprint("products", __name__, url_prefix="/api/products")


@products_bp.route("/categories", methods=["GET"])
@auth_required
def list_categories(user):
    cats = Category.query.filter_by(user_id=user.id).order_by(Category.name.asc()).all()
    return jsonify({"categories": [c.to_dict() for c in cats]}), 200


@products_bp.route("/categories", methods=["POST"])
@auth_required
def create_category(user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Category name is required"}), 400
    existing = Category.query.filter_by(user_id=user.id, name=name).first()
    if existing:
        return jsonify({"category": existing.to_dict()}), 200
    cat = Category(user_id=user.id, name=name, description=(data.get("description") or "").strip())
    db.session.add(cat)
    db.session.commit()
    return jsonify({"category": cat.to_dict()}), 201


@products_bp.route("", methods=["GET"])
@auth_required
def list_products(user):
    search = (request.args.get("search") or "").strip()
    category_id = request.args.get("category_id")
    stock_status = request.args.get("stock_status")
    sort_by = request.args.get("sort_by", "created_at")
    sort_dir = request.args.get("sort_dir", "desc")
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 15))))

    query = Product.query.filter_by(user_id=user.id)

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(like),
                Product.sku.ilike(like),
                Product.description.ilike(like),
            )
        )
    if category_id:
        try:
            query = query.filter(Product.category_id == int(category_id))
        except ValueError:
            pass

    if stock_status == "out_of_stock":
        query = query.filter(Product.current_stock <= 0)
    elif stock_status == "low_stock":
        query = query.filter(Product.current_stock > 0, Product.current_stock <= Product.min_stock_threshold)
    elif stock_status == "in_stock":
        query = query.filter(Product.current_stock > Product.min_stock_threshold)

    sort_map = {
        "name": Product.name,
        "sku": Product.sku,
        "current_stock": Product.current_stock,
        "selling_price": Product.selling_price,
        "purchase_price": Product.purchase_price,
        "created_at": Product.created_at,
    }
    sort_col = sort_map.get(sort_by, Product.created_at)
    query = query.order_by(sort_col.asc() if sort_dir == "asc" else sort_col.desc())

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "products": [p.to_dict() for p in paginated.items],
        "pagination": {
            "page": paginated.page,
            "per_page": paginated.per_page,
            "total": paginated.total,
            "pages": paginated.pages,
        },
    }), 200


@products_bp.route("", methods=["POST"])
@auth_required
def create_product(user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    sku = (data.get("sku") or "").strip().upper()
    if not name or not sku:
        return jsonify({"error": "Product name and SKU are required"}), 400

    if Product.query.filter_by(user_id=user.id, sku=sku).first():
        return jsonify({"error": f"SKU '{sku}' already exists"}), 409

    purchase_price, err = parse_non_negative_float(data.get("purchase_price", 0), "purchase_price")
    if err:
        return jsonify({"error": err}), 400

    selling_price, err = parse_non_negative_float(data.get("selling_price", 0), "selling_price")
    if err:
        return jsonify({"error": err}), 400

    current_stock, err = parse_positive_int(data.get("current_stock", 0), "current_stock", allow_zero=True)
    if err:
        return jsonify({"error": err}), 400

    min_threshold, err = parse_positive_int(data.get("min_stock_threshold", 10), "min_stock_threshold", allow_zero=True)
    if err:
        return jsonify({"error": err}), 400

    max_threshold, err = parse_positive_int(data.get("max_stock_threshold", 200), "max_stock_threshold", allow_zero=True)
    if err:
        return jsonify({"error": err}), 400

    category_id = data.get("category_id")
    if not category_id and data.get("category_name"):
        cat_name = data["category_name"].strip()
        cat = Category.query.filter_by(user_id=user.id, name=cat_name).first()
        if not cat:
            cat = Category(user_id=user.id, name=cat_name)
            db.session.add(cat)
            db.session.flush()
        category_id = cat.id
    elif category_id:
        cat = Category.query.filter_by(id=category_id, user_id=user.id).first()
        if not cat:
            return jsonify({"error": "Invalid category"}), 400

    supplier_id = data.get("supplier_id")
    if supplier_id:
        sup = Supplier.query.filter_by(id=supplier_id, user_id=user.id).first()
        if not sup:
            return jsonify({"error": "Invalid supplier"}), 400

    product = Product(
        user_id=user.id,
        name=name,
        sku=sku,
        category_id=category_id,
        supplier_id=supplier_id,
        description=(data.get("description") or "").strip(),
        purchase_price=purchase_price,
        selling_price=selling_price,
        current_stock=current_stock,
        min_stock_threshold=min_threshold,
        max_stock_threshold=max_threshold,
    )
    db.session.add(product)
    db.session.flush()

    if current_stock > 0:
        db.session.add(InventoryTransaction(
            user_id=user.id,
            product_id=product.id,
            transaction_type="stock_in",
            quantity_change=current_stock,
            previous_stock=0,
            new_stock=current_stock,
            unit_cost=purchase_price,
            reference_type="manual",
            notes="Initial stock on product creation",
        ))

    sync_alerts_for_product(product)
    db.session.commit()
    return jsonify({"product": product.to_dict()}), 201


@products_bp.route("/<int:product_id>", methods=["GET"])
@auth_required
def get_product(user, product_id):
    product = Product.query.filter_by(id=product_id, user_id=user.id).first()
    if not product:
        return jsonify({"error": "Product not found"}), 404
    txs = (
        InventoryTransaction.query.filter_by(user_id=user.id, product_id=product.id)
        .order_by(InventoryTransaction.created_at.desc())
        .limit(25)
        .all()
    )
    return jsonify({
        "product": product.to_dict(),
        "transactions": [t.to_dict() for t in txs],
    }), 200


@products_bp.route("/<int:product_id>", methods=["PUT"])
@auth_required
def update_product(user, product_id):
    product = Product.query.filter_by(id=product_id, user_id=user.id).first()
    if not product:
        return jsonify({"error": "Product not found"}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data and data["name"]:
        product.name = data["name"].strip()
    if "sku" in data and data["sku"]:
        new_sku = data["sku"].strip().upper()
        dup = Product.query.filter(Product.user_id == user.id, Product.sku == new_sku, Product.id != product.id).first()
        if dup:
            return jsonify({"error": f"SKU '{new_sku}' already in use"}), 409
        product.sku = new_sku
    if "description" in data:
        product.description = (data["description"] or "").strip()
    if "category_id" in data:
        if data["category_id"]:
            cat = Category.query.filter_by(id=data["category_id"], user_id=user.id).first()
            if not cat:
                return jsonify({"error": "Invalid category"}), 400
            product.category_id = cat.id
        else:
            product.category_id = None
    if "supplier_id" in data:
        if data["supplier_id"]:
            sup = Supplier.query.filter_by(id=data["supplier_id"], user_id=user.id).first()
            if not sup:
                return jsonify({"error": "Invalid supplier"}), 400
            product.supplier_id = sup.id
        else:
            product.supplier_id = None
    if "purchase_price" in data:
        val, err = parse_non_negative_float(data["purchase_price"], "purchase_price")
        if err:
            return jsonify({"error": err}), 400
        product.purchase_price = val
    if "selling_price" in data:
        val, err = parse_non_negative_float(data["selling_price"], "selling_price")
        if err:
            return jsonify({"error": err}), 400
        product.selling_price = val
    if "min_stock_threshold" in data:
        val, err = parse_positive_int(data["min_stock_threshold"], "min_stock_threshold", allow_zero=True)
        if err:
            return jsonify({"error": err}), 400
        product.min_stock_threshold = val
    if "max_stock_threshold" in data:
        val, err = parse_positive_int(data["max_stock_threshold"], "max_stock_threshold", allow_zero=True)
        if err:
            return jsonify({"error": err}), 400
        product.max_stock_threshold = val
    if "current_stock" in data:
        new_stock, err = parse_positive_int(data["current_stock"], "current_stock", allow_zero=True)
        if err:
            return jsonify({"error": err}), 400
        if new_stock != product.current_stock:
            diff = new_stock - product.current_stock
            prev = product.current_stock
            product.current_stock = new_stock
            db.session.add(InventoryTransaction(
                user_id=user.id,
                product_id=product.id,
                transaction_type="adjustment",
                quantity_change=diff,
                previous_stock=prev,
                new_stock=new_stock,
                unit_cost=product.purchase_price,
                reference_type="manual",
                notes="Stock updated via product edit",
            ))

    sync_alerts_for_product(product)
    db.session.commit()
    return jsonify({"product": product.to_dict()}), 200


@products_bp.route("/<int:product_id>", methods=["DELETE"])
@auth_required
def delete_product(user, product_id):
    product = Product.query.filter_by(id=product_id, user_id=user.id).first()
    if not product:
        return jsonify({"error": "Product not found"}), 404
    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": "Product deleted"}), 200


@products_bp.route("/export", methods=["GET"])
@auth_required
def export_products_csv(user):
    products = Product.query.filter_by(user_id=user.id).order_by(Product.id.asc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "SKU", "Name", "Category", "Supplier", "Purchase Price",
        "Selling Price", "Current Stock", "Min Threshold", "Stock Value", "Status"
    ])
    for p in products:
        d = p.to_dict()
        writer.writerow([
            d["id"], d["sku"], d["name"], d["category_name"], d["supplier_name"] or "",
            d["purchase_price"], d["selling_price"], d["current_stock"],
            d["min_stock_threshold"], d["stock_value"], d["stock_status"]
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=stockpilot_products.csv"},
    )


@products_bp.route("/import", methods=["POST"])
@auth_required
def import_products_csv(user):
    if "file" in request.files:
        content = request.files["file"].read().decode("utf-8-sig")
    else:
        data = request.get_json(silent=True) or {}
        content = data.get("csv_content") or ""

    if not content.strip():
        return jsonify({"error": "CSV file or content is required"}), 400

    reader = csv.DictReader(io.StringIO(content))
    created = 0
    updated = 0
    errors = []

    for idx, row in enumerate(reader, start=2):
        sku = (row.get("sku") or row.get("SKU") or "").strip().upper()
        name = (row.get("name") or row.get("Name") or "").strip()
        if not sku or not name:
            errors.append(f"Row {idx}: missing sku or name")
            continue

        try:
            purchase_price = max(0.0, float(row.get("purchase_price") or row.get("Purchase Price") or 0))
            selling_price = max(0.0, float(row.get("selling_price") or row.get("Selling Price") or 0))
            stock = max(0, int(float(row.get("current_stock") or row.get("Current Stock") or 0)))
            min_t = max(0, int(float(row.get("min_stock_threshold") or row.get("Min Threshold") or 10)))
        except ValueError:
            errors.append(f"Row {idx}: invalid numeric values")
            continue

        cat_name = (row.get("category") or row.get("Category") or "").strip()
        cat_id = None
        if cat_name:
            cat = Category.query.filter_by(user_id=user.id, name=cat_name).first()
            if not cat:
                cat = Category(user_id=user.id, name=cat_name)
                db.session.add(cat)
                db.session.flush()
            cat_id = cat.id

        existing = Product.query.filter_by(user_id=user.id, sku=sku).first()
        if existing:
            existing.name = name
            existing.purchase_price = purchase_price
            existing.selling_price = selling_price
            existing.current_stock = stock
            existing.min_stock_threshold = min_t
            if cat_id:
                existing.category_id = cat_id
            sync_alerts_for_product(existing)
            updated += 1
        else:
            p = Product(
                user_id=user.id,
                sku=sku,
                name=name,
                category_id=cat_id,
                purchase_price=purchase_price,
                selling_price=selling_price,
                current_stock=stock,
                min_stock_threshold=min_t,
            )
            db.session.add(p)
            db.session.flush()
            sync_alerts_for_product(p)
            created += 1

    db.session.commit()
    return jsonify({
        "created": created,
        "updated": updated,
        "errors": errors,
    }), 200
