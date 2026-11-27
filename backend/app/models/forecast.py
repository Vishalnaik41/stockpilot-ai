import json
from app.models import db
from app.models.user import utcnow


class Forecast(db.Model):
    __tablename__ = "forecasts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    model_type = db.Column(db.String(60), nullable=False)  # random_forest, moving_average_baseline
    horizon_days = db.Column(db.Integer, nullable=False, default=30)
    predicted_7d_demand = db.Column(db.Float, nullable=False, default=0.0)
    predicted_30d_demand = db.Column(db.Float, nullable=False, default=0.0)
    daily_predictions_json = db.Column(db.Text, nullable=False, default="[]")
    historical_series_json = db.Column(db.Text, nullable=False, default="[]")
    mae = db.Column(db.Float, nullable=True)
    rmse = db.Column(db.Float, nullable=True)
    mape = db.Column(db.Float, nullable=True)
    baseline_mae = db.Column(db.Float, nullable=True)
    baseline_rmse = db.Column(db.Float, nullable=True)
    training_days = db.Column(db.Integer, nullable=False, default=0)
    data_sufficient = db.Column(db.Boolean, nullable=False, default=False)
    explanation = db.Column(db.Text, nullable=True)
    recommended_reorder_qty = db.Column(db.Integer, nullable=False, default=0)
    generated_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "product_id": self.product_id,
            "product_name": self.product_rel.name if self.product_rel else None,
            "product_sku": self.product_rel.sku if self.product_rel else None,
            "current_stock": self.product_rel.current_stock if self.product_rel else None,
            "min_stock_threshold": self.product_rel.min_stock_threshold if self.product_rel else None,
            "model_type": self.model_type,
            "horizon_days": self.horizon_days,
            "predicted_7d_demand": round(float(self.predicted_7d_demand), 1),
            "predicted_30d_demand": round(float(self.predicted_30d_demand), 1),
            "daily_predictions": json.loads(self.daily_predictions_json or "[]"),
            "historical_series": json.loads(self.historical_series_json or "[]"),
            "mae": round(float(self.mae), 3) if self.mae is not None else None,
            "rmse": round(float(self.rmse), 3) if self.rmse is not None else None,
            "mape": round(float(self.mape), 2) if self.mape is not None else None,
            "baseline_mae": round(float(self.baseline_mae), 3) if self.baseline_mae is not None else None,
            "baseline_rmse": round(float(self.baseline_rmse), 3) if self.baseline_rmse is not None else None,
            "training_days": int(self.training_days),
            "data_sufficient": bool(self.data_sufficient),
            "explanation": self.explanation or "",
            "recommended_reorder_qty": int(self.recommended_reorder_qty),
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
        }
