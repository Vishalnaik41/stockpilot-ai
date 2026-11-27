from app.models import db
from app.models.user import utcnow


class Sale(db.Model):
    __tablename__ = "sales"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sale_number = db.Column(db.String(40), nullable=False, index=True)
    customer_name = db.Column(db.String(150), nullable=False, default="Walk-in Customer")
    customer_email = db.Column(db.String(255), nullable=True)
    total_amount = db.Column(db.Float, nullable=False, default=0.0)
    total_cost = db.Column(db.Float, nullable=False, default=0.0)
    profit = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(30), nullable=False, default="completed")
    notes = db.Column(db.Text, nullable=True)
    sale_date = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    items = db.relationship("SaleItem", backref="sale_rel", lazy=True, cascade="all, delete-orphan")

    def to_dict(self, include_items=True):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "sale_number": self.sale_number,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "total_amount": round(float(self.total_amount), 2),
            "total_cost": round(float(self.total_cost), 2),
            "profit": round(float(self.profit), 2),
            "status": self.status,
            "notes": self.notes,
            "sale_date": self.sale_date.isoformat() if self.sale_date else None,
            "is_demo": self.is_demo,
            "item_count": sum(i.quantity for i in (self.items or [])),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_items:
            data["items"] = [i.to_dict() for i in (self.items or [])]
        return data


class SaleItem(db.Model):
    __tablename__ = "sale_items"
    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_sale_item_positive_qty"),
    )

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    unit_cost = db.Column(db.Float, nullable=False, default=0.0)
    subtotal = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "sale_id": self.sale_id,
            "product_id": self.product_id,
            "product_name": self.product_rel.name if self.product_rel else "Deleted Product",
            "product_sku": self.product_rel.sku if self.product_rel else "",
            "quantity": int(self.quantity),
            "unit_price": round(float(self.unit_price), 2),
            "unit_cost": round(float(self.unit_cost), 2),
            "subtotal": round(float(self.subtotal), 2),
        }
