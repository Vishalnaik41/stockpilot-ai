from app.models import db
from app.models.user import utcnow


class Product(db.Model):
    __tablename__ = "products"
    __table_args__ = (
        db.UniqueConstraint("user_id", "sku", name="uq_product_user_sku"),
        db.CheckConstraint("current_stock >= 0", name="ck_product_nonneg_stock"),
        db.CheckConstraint("purchase_price >= 0", name="ck_product_nonneg_purchase"),
        db.CheckConstraint("selling_price >= 0", name="ck_product_nonneg_selling"),
        db.CheckConstraint("min_stock_threshold >= 0", name="ck_product_nonneg_min"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sku = db.Column(db.String(64), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True, index=True)
    description = db.Column(db.Text, nullable=True)
    purchase_price = db.Column(db.Float, nullable=False, default=0.0)
    selling_price = db.Column(db.Float, nullable=False, default=0.0)
    current_stock = db.Column(db.Integer, nullable=False, default=0)
    min_stock_threshold = db.Column(db.Integer, nullable=False, default=10)
    max_stock_threshold = db.Column(db.Integer, nullable=False, default=200)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    sale_items = db.relationship("SaleItem", backref="product_rel", lazy=True, cascade="all, delete-orphan")
    transactions = db.relationship(
        "InventoryTransaction", backref="product_rel", lazy=True, cascade="all, delete-orphan"
    )
    forecasts = db.relationship("Forecast", backref="product_rel", lazy=True, cascade="all, delete-orphan")
    alerts = db.relationship("StockAlert", backref="product_rel", lazy=True, cascade="all, delete-orphan")

    @property
    def stock_status(self):
        if self.current_stock <= 0:
            return "out_of_stock"
        if self.current_stock <= self.min_stock_threshold:
            return "low_stock"
        if self.max_stock_threshold and self.current_stock > self.max_stock_threshold:
            return "overstock"
        return "in_stock"

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "sku": self.sku,
            "name": self.name,
            "category_id": self.category_id,
            "category_name": self.category_rel.name if self.category_rel else "Uncategorized",
            "supplier_id": self.supplier_id,
            "supplier_name": self.supplier_rel.company_name if self.supplier_rel else None,
            "supplier_lead_time_days": self.supplier_rel.lead_time_days if self.supplier_rel else 5,
            "description": self.description or "",
            "purchase_price": round(float(self.purchase_price), 2),
            "selling_price": round(float(self.selling_price), 2),
            "current_stock": int(self.current_stock),
            "min_stock_threshold": int(self.min_stock_threshold),
            "max_stock_threshold": int(self.max_stock_threshold or 200),
            "stock_value": round(float(self.purchase_price) * int(self.current_stock), 2),
            "retail_value": round(float(self.selling_price) * int(self.current_stock), 2),
            "stock_status": self.stock_status,
            "is_demo": self.is_demo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
