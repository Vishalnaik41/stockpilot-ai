from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify
from sqlalchemy import func
from app.models import db, Product, Category, Sale, SaleItem, InventoryTransaction, StockAlert, Forecast
from app.utils.auth import auth_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.route("/stats", methods=["GET"])
@auth_required
def get_dashboard_stats(user):
    products = Product.query.filter_by(user_id=user.id).all()
    total_products = len(products)
    total_units = sum(p.current_stock for p in products)
    total_inventory_value = round(sum(p.current_stock * p.purchase_price for p in products), 2)
    low_stock_products = [p for p in products if 0 < p.current_stock <= p.min_stock_threshold]
    out_of_stock_products = [p for p in products if p.current_stock <= 0]

    sales_agg = (
        db.session.query(
            func.count(Sale.id).label("cnt"),
            func.coalesce(func.sum(Sale.total_amount), 0).label("rev"),
            func.coalesce(func.sum(Sale.profit), 0).label("profit"),
        )
        .filter(Sale.user_id == user.id, Sale.status == "completed")
        .first()
    )

    unresolved_alerts = StockAlert.query.filter_by(user_id=user.id, is_resolved=False).all()
    reorder_product_ids = {
        a.product_id for a in unresolved_alerts if a.alert_type in ("low_stock", "out_of_stock", "fast_moving")
    }

    # Monthly sales chart (last 6 months)
    six_months_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=180)
    monthly_rows = (
        db.session.query(
            func.strftime("%Y-%m", Sale.sale_date).label("month"),
            func.count(Sale.id).label("orders"),
            func.sum(Sale.total_amount).label("revenue"),
            func.sum(Sale.profit).label("profit"),
        )
        .filter(Sale.user_id == user.id, Sale.status == "completed", Sale.sale_date >= six_months_ago)
        .group_by(func.strftime("%Y-%m", Sale.sale_date))
        .order_by(func.strftime("%Y-%m", Sale.sale_date))
        .all()
    )
    monthly_sales = [
        {
            "month": r.month,
            "orders": int(r.orders),
            "revenue": round(float(r.revenue or 0), 2),
            "profit": round(float(r.profit or 0), 2),
        }
        for r in monthly_rows
    ]

    # Inventory distribution by category
    cat_dist = (
        db.session.query(
            func.coalesce(Category.name, "Uncategorized").label("name"),
            func.count(Product.id).label("products"),
            func.coalesce(func.sum(Product.current_stock), 0).label("units"),
            func.coalesce(func.sum(Product.current_stock * Product.purchase_price), 0).label("value"),
        )
        .outerjoin(Category, Category.id == Product.category_id)
        .filter(Product.user_id == user.id)
        .group_by(Category.name)
        .all()
    )
    inventory_distribution = [
        {
            "name": r.name,
            "products": int(r.products),
            "units": int(r.units),
            "value": round(float(r.value or 0), 2),
        }
        for r in cat_dist
    ]

    # Top-selling products
    top_rows = (
        db.session.query(
            Product.id,
            Product.name,
            Product.sku,
            Product.current_stock,
            func.sum(SaleItem.quantity).label("units_sold"),
            func.sum(SaleItem.subtotal).label("revenue"),
        )
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(Sale.user_id == user.id, Sale.status == "completed")
        .group_by(Product.id)
        .order_by(func.sum(SaleItem.quantity).desc())
        .limit(5)
        .all()
    )
    top_selling = [
        {
            "id": r.id,
            "name": r.name,
            "sku": r.sku,
            "current_stock": int(r.current_stock),
            "units_sold": int(r.units_sold),
            "revenue": round(float(r.revenue or 0), 2),
        }
        for r in top_rows
    ]

    # Recent transactions
    recent_txs = (
        InventoryTransaction.query.filter_by(user_id=user.id)
        .order_by(InventoryTransaction.created_at.desc())
        .limit(6)
        .all()
    )

    # Demand forecasting overview (top 5 latest forecasts)
    forecast_rows = (
        Forecast.query.filter_by(user_id=user.id)
        .order_by(Forecast.generated_at.desc())
        .limit(20)
        .all()
    )
    seen_prods = set()
    forecast_overview = []
    for fc in forecast_rows:
        if fc.product_id not in seen_prods:
            seen_prods.add(fc.product_id)
            forecast_overview.append({
                "product_id": fc.product_id,
                "product_name": fc.product_rel.name if fc.product_rel else "",
                "current_stock": fc.product_rel.current_stock if fc.product_rel else 0,
                "predicted_7d_demand": round(fc.predicted_7d_demand, 1),
                "predicted_30d_demand": round(fc.predicted_30d_demand, 1),
                "recommended_reorder_qty": fc.recommended_reorder_qty,
                "model_type": fc.model_type,
            })
        if len(forecast_overview) >= 5:
            break

    return jsonify({
        "summary": {
            "total_products": total_products,
            "total_inventory_value": total_inventory_value,
            "total_units_in_stock": total_units,
            "low_stock_count": len(low_stock_products),
            "out_of_stock_count": len(out_of_stock_products),
            "total_sales": int(sales_agg.cnt or 0),
            "estimated_revenue": round(float(sales_agg.rev or 0), 2),
            "estimated_profit": round(float(sales_agg.profit or 0), 2),
            "reorder_required_count": len(reorder_product_ids),
        },
        "monthly_sales": monthly_sales,
        "inventory_distribution": inventory_distribution,
        "top_selling_products": top_selling,
        "low_stock_alerts": [a.to_dict() for a in unresolved_alerts[:6]],
        "recent_transactions": [t.to_dict() for t in recent_txs],
        "forecast_overview": forecast_overview,
    }), 200
