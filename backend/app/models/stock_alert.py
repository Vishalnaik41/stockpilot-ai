from app.models import db
from app.models.user import utcnow


class StockAlert(db.Model):
    __tablename__ = "stock_alerts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    alert_type = db.Column(db.String(40), nullable=False, index=True)  # low_stock, out_of_stock, overstock, fast_moving, slow_moving
    severity = db.Column(db.String(20), nullable=False, default="warning")  # critical, warning, info
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    recommended_reorder_qty = db.Column(db.Integer, nullable=False, default=0)
    is_resolved = db.Column(db.Boolean, default=False, nullable=False, index=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "product_id": self.product_id,
            "product_name": self.product_rel.name if self.product_rel else None,
            "product_sku": self.product_rel.sku if self.product_rel else None,
            "current_stock": self.product_rel.current_stock if self.product_rel else None,
            "min_stock_threshold": self.product_rel.min_stock_threshold if self.product_rel else None,
            "alert_type": self.alert_type,
            "severity": self.severity,
            "title": self.title,
            "message": self.message,
            "reason": self.reason,
            "recommended_reorder_qty": int(self.recommended_reorder_qty),
            "is_resolved": bool(self.is_resolved),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
