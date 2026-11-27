from app.models import db, Product, InventoryTransaction, Sale, SaleItem
from app.services.alert_service import sync_alerts_for_product


class InsufficientStockError(ValueError):
    pass


def adjust_product_stock(
    user_id: int,
    product_id: int,
    quantity_delta: int,
    transaction_type: str,
    notes: str = "",
    unit_cost: float = None,
    reference_type: str = "manual",
    reference_id: int = None,
):
    product = Product.query.filter_by(id=product_id, user_id=user_id).first()
    if not product:
        raise ValueError("Product not found")

    prev_stock = int(product.current_stock)
    new_stock = prev_stock + int(quantity_delta)
    if new_stock < 0:
        raise InsufficientStockError(
            f"Insufficient stock for {product.name} ({product.sku}). "
            f"Available: {prev_stock}, requested reduction: {abs(quantity_delta)}"
        )

    product.current_stock = new_stock
    cost = float(unit_cost) if unit_cost is not None else float(product.purchase_price)

    tx = InventoryTransaction(
        user_id=user_id,
        product_id=product.id,
        transaction_type=transaction_type,
        quantity_change=int(quantity_delta),
        previous_stock=prev_stock,
        new_stock=new_stock,
        unit_cost=cost,
        reference_type=reference_type,
        reference_id=reference_id,
        notes=notes,
    )
    db.session.add(tx)
    sync_alerts_for_product(product)
    return product, tx


def create_sale_transaction(
    user_id: int,
    items_payload: list,
    customer_name: str = "Walk-in Customer",
    customer_email: str = None,
    notes: str = None,
    sale_date=None,
):
    if not items_payload or not isinstance(items_payload, list):
        raise ValueError("At least one sale item is required")

    count = Sale.query.filter_by(user_id=user_id).count()
    sale_number = f"SL-{1000 + count + 1}"

    sale = Sale(
        user_id=user_id,
        sale_number=sale_number,
        customer_name=(customer_name or "Walk-in Customer").strip(),
        customer_email=customer_email.strip() if customer_email else None,
        notes=notes,
        status="completed",
    )
    if sale_date:
        sale.sale_date = sale_date

    db.session.add(sale)
    db.session.flush()

    total_amount = 0.0
    total_cost = 0.0

    for row in items_payload:
        product_id = row.get("product_id")
        qty = row.get("quantity")
        try:
            qty = int(qty)
        except (TypeError, ValueError):
            raise ValueError("Quantity must be a positive integer")
        if qty <= 0:
            raise ValueError("Quantity must be greater than zero")

        product = Product.query.filter_by(id=product_id, user_id=user_id).first()
        if not product:
            raise ValueError(f"Product ID {product_id} not found")

        if product.current_stock < qty:
            raise InsufficientStockError(
                f"Insufficient stock for {product.name} ({product.sku}). "
                f"Available: {product.current_stock}, requested: {qty}"
            )

        unit_price = float(row.get("unit_price", product.selling_price))
        unit_cost = float(product.purchase_price)
        subtotal = round(unit_price * qty, 2)
        cost_subtotal = round(unit_cost * qty, 2)

        sale_item = SaleItem(
            sale_id=sale.id,
            product_id=product.id,
            quantity=qty,
            unit_price=unit_price,
            unit_cost=unit_cost,
            subtotal=subtotal,
        )
        db.session.add(sale_item)

        prev_stock = int(product.current_stock)
        product.current_stock = prev_stock - qty

        tx = InventoryTransaction(
            user_id=user_id,
            product_id=product.id,
            transaction_type="sale",
            quantity_change=-qty,
            previous_stock=prev_stock,
            new_stock=product.current_stock,
            unit_cost=unit_cost,
            reference_type="sale",
            reference_id=sale.id,
            notes=f"Sale {sale_number} ({qty} units)",
        )
        db.session.add(tx)
        sync_alerts_for_product(product)

        total_amount += subtotal
        total_cost += cost_subtotal

    sale.total_amount = round(total_amount, 2)
    sale.total_cost = round(total_cost, 2)
    sale.profit = round(total_amount - total_cost, 2)

    db.session.commit()
    return sale
