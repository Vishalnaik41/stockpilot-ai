from app.models import db
from app.models.user import utcnow


class InventoryTransaction(db.Model):
    __tablename__ = "inventory_transactions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    transaction_type = db.Column(db.String(30), nullable=False, index=True)  # stock_in, stock_out, adjustment, sale, purchase
    quantity_change = db.Column(db.Integer, nullable=False)
    previous_stock = db.Column(db.Integer, nullable=False)
    new_stock = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Float, nullable=False, default=0.0)
    reference_type = db.Column(db.String(40), nullable=True)  # sale, purchase_order, manual
    reference_id = db.Column(db.Integer, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "product_id": self.product_id,
            "product_name": self.product_rel.name if self.product_rel else "Deleted Product",
            "product_sku": self.product_rel.sku if self.product_rel else "",
            "transaction_type": self.transaction_type,
            "quantity_change": int(self.quantity_change),
            "previous_stock": int(self.previous_stock),
            "new_stock": int(self.new_stock),
            "unit_cost": round(float(self.unit_cost), 2),
            "total_value": round(abs(int(self.quantity_change)) * float(self.unit_cost), 2),
            "reference_type": self.reference_type,
            "reference_id": self.reference_id,
            "notes": self.notes or "",
            "is_demo": self.is_demo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
