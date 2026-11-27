from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from sqlalchemy import func
from app.models import db, Product, Category, Sale, SaleItem, InventoryTransaction, Forecast
from app.utils.auth import auth_required

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _parse_date_range():
    days_param = request.args.get("days")
    start_param = request.args.get("start_date")
    end_param = request.args.get("end_date")
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if start_param and end_param:
        try:
            start_dt = datetime.fromisoformat(start_param[:10])
            end_dt = datetime.fromisoformat(end_param[:10]).replace(hour=23, minute=59, second=59)
            return start_dt, end_dt
        except ValueError:
            pass

    days = int(days_param) if days_param and days_param.isdigit() else 30
    days = max(1, min(365, days))
    return now - timedelta(days=days), now


@analytics_bp.route("/overview", methods=["GET"])
@auth_required
def analytics_overview(user):
    start_dt, end_dt = _parse_date_range()

    sales = Sale.query.filter(
        Sale.user_id == user.id,
        Sale.status == "completed",
        Sale.sale_date >= start_dt,
        Sale.sale_date <= end_dt,
    ).all()

    total_revenue = sum(s.total_amount for s in sales)
    total_profit = sum(s.profit for s in sales)
    total_sales_count = len(sales)
    total_units_sold = sum(sum(i.quantity for i in s.items) for s in sales)

    products = Product.query.filter_by(user_id=user.id).all()
    inventory_cost_val = sum(p.current_stock * p.purchase_price for p in products)
    inventory_retail_val = sum(p.current_stock * p.selling_price for p in products)

    # Category-wise sales
    cat_rows = (
        db.session.query(
            func.coalesce(Category.name, "Uncategorized").label("category"),
            func.sum(SaleItem.subtotal).label("revenue"),
            func.sum(SaleItem.quantity).label("units"),
        )
        .join(Product, Product.id == SaleItem.product_id)
        .outerjoin(Category, Category.id == Product.category_id)
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(
            Sale.user_id == user.id,
            Sale.status == "completed",
            Sale.sale_date >= start_dt,
            Sale.sale_date <= end_dt,
        )
        .group_by(Category.name)
        .all()
    )
    category_sales = [
        {"name": r.category, "revenue": round(float(r.revenue or 0), 2), "units": int(r.units or 0)}
        for r in cat_rows
    ]

    # Stock movement trends (daily stock in vs out)
    tx_rows = (
        db.session.query(
            func.date(InventoryTransaction.created_at).label("day"),
            InventoryTransaction.transaction_type,
            func.sum(InventoryTransaction.quantity_change).label("net_qty"),
        )
        .filter(
            InventoryTransaction.user_id == user.id,
            InventoryTransaction.created_at >= start_dt,
            InventoryTransaction.created_at <= end_dt,
        )
        .group_by(func.date(InventoryTransaction.created_at), InventoryTransaction.transaction_type)
        .order_by(func.date(InventoryTransaction.created_at))
        .all()
    )
    movement_map = {}
    for r in tx_rows:
        d = str(r.day)
        if d not in movement_map:
            movement_map[d] = {"date": d, "stock_in": 0, "stock_out": 0}
        if r.net_qty >= 0:
            movement_map[d]["stock_in"] += int(r.net_qty)
        else:
            movement_map[d]["stock_out"] += abs(int(r.net_qty))

    return jsonify({
        "overview": {
            "total_revenue": round(total_revenue, 2),
            "total_profit": round(total_profit, 2),
            "total_sales": total_sales_count,
            "total_units_sold": total_units_sold,
            "inventory_cost_valuation": round(inventory_cost_val, 2),
            "inventory_retail_valuation": round(inventory_retail_val, 2),
            "avg_order_value": round(total_revenue / total_sales_count, 2) if total_sales_count else 0.0,
        },
        "category_sales": category_sales,
        "stock_movement": sorted(movement_map.values(), key=lambda x: x["date"]),
    }), 200


@analytics_bp.route("/sales", methods=["GET"])
@auth_required
def analytics_sales(user):
    start_dt, end_dt = _parse_date_range()
    rows = (
        db.session.query(
            func.date(Sale.sale_date).label("day"),
            func.count(Sale.id).label("orders"),
            func.sum(Sale.total_amount).label("revenue"),
            func.sum(Sale.profit).label("profit"),
        )
        .filter(
            Sale.user_id == user.id,
            Sale.status == "completed",
            Sale.sale_date >= start_dt,
            Sale.sale_date <= end_dt,
        )
        .group_by(func.date(Sale.sale_date))
        .order_by(func.date(Sale.sale_date))
        .all()
    )
    daily_sales = [
        {
            "date": str(r.day),
            "orders": int(r.orders),
            "revenue": round(float(r.revenue or 0), 2),
            "profit": round(float(r.profit or 0), 2),
        }
        for r in rows
    ]

    # Monthly aggregation
    monthly_map = {}
    for d in daily_sales:
        m = d["date"][:7]
        if m not in monthly_map:
            monthly_map[m] = {"month": m, "orders": 0, "revenue": 0.0, "profit": 0.0}
        monthly_map[m]["orders"] += d["orders"]
        monthly_map[m]["revenue"] = round(monthly_map[m]["revenue"] + d["revenue"], 2)
        monthly_map[m]["profit"] = round(monthly_map[m]["profit"] + d["profit"], 2)

    return jsonify({
        "daily_sales": daily_sales,
        "monthly_sales": sorted(monthly_map.values(), key=lambda x: x["month"]),
    }), 200


@analytics_bp.route("/products", methods=["GET"])
@auth_required
def analytics_products(user):
    start_dt, end_dt = _parse_date_range()

    sold_rows = (
        db.session.query(
            SaleItem.product_id,
            func.sum(SaleItem.quantity).label("units_sold"),
            func.sum(SaleItem.subtotal).label("revenue"),
        )
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(
            Sale.user_id == user.id,
            Sale.status == "completed",
            Sale.sale_date >= start_dt,
            Sale.sale_date <= end_dt,
        )
        .group_by(SaleItem.product_id)
        .all()
    )
    sold_map = {r.product_id: {"units": int(r.units_sold), "revenue": round(float(r.revenue), 2)} for r in sold_rows}

    products = Product.query.filter_by(user_id=user.id).all()
    enriched = []
    for p in products:
        stats = sold_map.get(p.id, {"units": 0, "revenue": 0.0})
        latest_fc = (
            Forecast.query.filter_by(user_id=user.id, product_id=p.id)
            .order_by(Forecast.generated_at.desc())
            .first()
        )
        enriched.append({
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "category": p.category_rel.name if p.category_rel else "Uncategorized",
            "current_stock": p.current_stock,
            "units_sold": stats["units"],
            "revenue": stats["revenue"],
            "predicted_30d_demand": round(latest_fc.predicted_30d_demand, 1) if latest_fc else None,
        })

    best_selling = sorted(enriched, key=lambda x: x["units_sold"], reverse=True)[:8]
    slow_moving = sorted(enriched, key=lambda x: (x["units_sold"], -x["current_stock"]))[:8]

    return jsonify({
        "best_selling": best_selling,
        "slow_moving": slow_moving,
    }), 200
