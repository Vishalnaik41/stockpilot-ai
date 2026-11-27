from datetime import datetime, timedelta, timezone
from app.models import db, Product, Sale, SaleItem, Forecast, StockAlert, PurchaseOrder, PurchaseOrderItem


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _pending_po_qty(user_id: int, product_id: int) -> int:
    total = (
        db.session.query(db.func.coalesce(db.func.sum(PurchaseOrderItem.quantity), 0))
        .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderItem.purchase_order_id)
        .filter(
            PurchaseOrder.user_id == user_id,
            PurchaseOrder.status.in_(["pending", "ordered"]),
            PurchaseOrderItem.product_id == product_id,
        )
        .scalar()
    )
    return int(total or 0)


def _recent_30d_sales_qty(user_id: int, product_id: int) -> int:
    cutoff = _utcnow() - timedelta(days=30)
    total = (
        db.session.query(db.func.coalesce(db.func.sum(SaleItem.quantity), 0))
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(
            Sale.user_id == user_id,
            Sale.status == "completed",
            Sale.sale_date >= cutoff,
            SaleItem.product_id == product_id,
        )
        .scalar()
    )
    return int(total or 0)


def sync_alerts_for_product(product: Product):
    """Evaluate real stock, sales velocity, and latest forecast to create/update StockAlert records."""
    user_id = product.user_id
    pending_po = _pending_po_qty(user_id, product.id)
    sold_30d = _recent_30d_sales_qty(user_id, product.id)
    avg_daily_sales = sold_30d / 30.0
    lead_time = product.supplier_rel.lead_time_days if product.supplier_rel else 5

    latest_forecast = (
        Forecast.query.filter_by(user_id=user_id, product_id=product.id)
        .order_by(Forecast.generated_at.desc())
        .first()
    )
    forecast_daily = (
        latest_forecast.predicted_30d_demand / 30.0
        if latest_forecast and latest_forecast.predicted_30d_demand > 0
        else avg_daily_sales
    )

    lead_demand = forecast_daily * lead_time
    safety_stock = product.min_stock_threshold
    reorder_qty = max(0, round(lead_demand + safety_stock - product.current_stock - pending_po))

    desired_alerts = []

    if product.current_stock <= 0:
        desired_alerts.append({
            "alert_type": "out_of_stock",
            "severity": "critical",
            "title": f"Out of Stock: {product.name}",
            "message": f"{product.name} ({product.sku}) has 0 units remaining.",
            "reason": (
                f"Current stock is 0 (minimum threshold: {product.min_stock_threshold}). "
                f"Estimated lead-time demand ({lead_time}d) is {lead_demand:.1f} units; "
                f"pending PO units: {pending_po}."
            ),
            "recommended_reorder_qty": max(reorder_qty, product.min_stock_threshold * 2),
        })
    elif product.current_stock <= product.min_stock_threshold:
        desired_alerts.append({
            "alert_type": "low_stock",
            "severity": "warning",
            "title": f"Low Stock Warning: {product.name}",
            "message": f"Only {product.current_stock} units left (threshold: {product.min_stock_threshold}).",
            "reason": (
                f"Current stock ({product.current_stock}) <= minimum threshold ({product.min_stock_threshold}). "
                f"Lead-time demand ({lead_time}d @ {forecast_daily:.2f}/day) = {lead_demand:.1f}, "
                f"safety stock = {safety_stock}, pending PO = {pending_po}."
            ),
            "recommended_reorder_qty": max(reorder_qty, 1),
        })
    elif product.max_stock_threshold and product.current_stock > product.max_stock_threshold:
        desired_alerts.append({
            "alert_type": "overstock",
            "severity": "info",
            "title": f"Overstock Alert: {product.name}",
            "message": f"Stock ({product.current_stock}) exceeds max threshold ({product.max_stock_threshold}).",
            "reason": (
                f"Current stock ({product.current_stock}) > max threshold ({product.max_stock_threshold}). "
                f"30-day sales velocity is {sold_30d} units ({avg_daily_sales:.2f}/day)."
            ),
            "recommended_reorder_qty": 0,
        })

    # Fast-moving / slow-moving identification based on real 30d sales
    if sold_30d >= 45 and product.current_stock > 0 and product.current_stock < (avg_daily_sales * 10):
        days_cover = product.current_stock / max(avg_daily_sales, 0.1)
        desired_alerts.append({
            "alert_type": "fast_moving",
            "severity": "warning",
            "title": f"Fast-Moving Stock Risk: {product.name}",
            "message": f"High demand ({sold_30d} units/30d); ~{days_cover:.1f} days of cover left.",
            "reason": (
                f"30-day sales ({sold_30d} units) indicate fast velocity ({avg_daily_sales:.2f}/day). "
                f"At current rate, stock covers {days_cover:.1f} days vs {lead_time}-day supplier lead time."
            ),
            "recommended_reorder_qty": max(reorder_qty, round(avg_daily_sales * 14)),
        })
    elif sold_30d <= 2 and product.current_stock > product.min_stock_threshold * 3:
        desired_alerts.append({
            "alert_type": "slow_moving",
            "severity": "info",
            "title": f"Slow-Moving Inventory: {product.name}",
            "message": f"Only {sold_30d} units sold in the last 30 days with {product.current_stock} units on hand.",
            "reason": (
                f"Low 30-day turnover ({sold_30d} units) relative to {product.current_stock} units in stock. "
                f"Consider promotions or pausing reorders."
            ),
            "recommended_reorder_qty": 0,
        })

    desired_types = {a["alert_type"] for a in desired_alerts}

    # Auto-resolve stale unresolved alerts for this product that no longer apply
    existing_open = StockAlert.query.filter_by(
        user_id=user_id, product_id=product.id, is_resolved=False
    ).all()
    existing_by_type = {}
    for al in existing_open:
        if al.alert_type not in desired_types:
            al.is_resolved = True
            al.resolved_at = _utcnow()
        else:
            existing_by_type[al.alert_type] = al

    for item in desired_alerts:
        al = existing_by_type.get(item["alert_type"])
        if al:
            al.severity = item["severity"]
            al.title = item["title"]
            al.message = item["message"]
            al.reason = item["reason"]
            al.recommended_reorder_qty = item["recommended_reorder_qty"]
        else:
            db.session.add(StockAlert(
                user_id=user_id,
                product_id=product.id,
                alert_type=item["alert_type"],
                severity=item["severity"],
                title=item["title"],
                message=item["message"],
                reason=item["reason"],
                recommended_reorder_qty=item["recommended_reorder_qty"],
            ))


def sync_all_alerts_for_user(user_id: int):
    products = Product.query.filter_by(user_id=user_id).all()
    for p in products:
        sync_alerts_for_product(p)
    db.session.commit()
