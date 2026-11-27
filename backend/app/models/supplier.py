from app.models import db
from app.models.user import utcnow


class Supplier(db.Model):
    __tablename__ = "suppliers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    company_name = db.Column(db.String(180), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(40), nullable=True)
    address = db.Column(db.Text, nullable=True)
    lead_time_days = db.Column(db.Integer, nullable=False, default=5)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    products = db.relationship("Product", backref="supplier_rel", lazy=True)
    purchase_orders = db.relationship("PurchaseOrder", backref="supplier_rel", lazy=True)

    def to_dict(self, include_products=False):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "company_name": self.company_name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "lead_time_days": self.lead_time_days,
            "is_demo": self.is_demo,
            "product_count": len(self.products) if self.products is not None else 0,
            "purchase_order_count": len(self.purchase_orders) if self.purchase_orders is not None else 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_products:
            data["products"] = [
                {"id": p.id, "name": p.name, "sku": p.sku, "current_stock": p.current_stock}
                for p in (self.products or [])
            ]
        return data
