import json
import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from app.models import db, Product, Sale, SaleItem, Forecast, PurchaseOrder, PurchaseOrderItem


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_pending_po_qty(user_id: int, product_id: int) -> int:
    rows = (
        db.session.query(db.func.coalesce(db.func.sum(PurchaseOrderItem.quantity), 0))
        .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderItem.purchase_order_id)
        .filter(
            PurchaseOrder.user_id == user_id,
            PurchaseOrder.status.in_(["pending", "ordered"]),
            PurchaseOrderItem.product_id == product_id,
        )
        .scalar()
    )
    return int(rows or 0)


def _build_daily_series(user_id: int, product_id: int):
    rows = (
        db.session.query(
            db.func.date(Sale.sale_date).label("day"),
            db.func.sum(SaleItem.quantity).label("qty"),
        )
        .join(SaleItem, Sale.id == SaleItem.sale_id)
        .filter(
            Sale.user_id == user_id,
            Sale.status == "completed",
            SaleItem.product_id == product_id,
        )
        .group_by(db.func.date(Sale.sale_date))
        .order_by(db.func.date(Sale.sale_date))
        .all()
    )
    if not rows:
        return pd.DataFrame(columns=["date", "qty"]), 0

    df = pd.DataFrame([{"date": pd.to_datetime(r.day), "qty": float(r.qty)} for r in rows])
    non_zero_days = int((df["qty"] > 0).sum())

    start_date = df["date"].min()
    end_date = max(df["date"].max(), pd.Timestamp(_utcnow().date()))
    full_range = pd.date_range(start=start_date, end=end_date, freq="D")

    full_df = pd.DataFrame({"date": full_range}).merge(df, on="date", how="left")
    full_df["qty"] = full_df["qty"].fillna(0.0)
    full_df = full_df.sort_values("date").reset_index(drop=True)
    return full_df, non_zero_days


def _build_features(df: pd.DataFrame) -> pd.DataFrame:
    feat = pd.DataFrame(index=df.index)
    feat["lag_1"] = df["qty"].shift(1)
    feat["lag_2"] = df["qty"].shift(2)
    feat["lag_3"] = df["qty"].shift(3)
    feat["lag_7"] = df["qty"].shift(7)
    feat["rolling_mean_7"] = df["qty"].shift(1).rolling(window=7, min_periods=1).mean()
    feat["rolling_std_7"] = df["qty"].shift(1).rolling(window=7, min_periods=1).std().fillna(0.0)
    feat["rolling_mean_14"] = df["qty"].shift(1).rolling(window=14, min_periods=1).mean()
    feat["day_of_week"] = df["date"].dt.dayofweek
    feat["is_weekend"] = (df["date"].dt.dayofweek >= 5).astype(int)
    feat["month"] = df["date"].dt.month
    feat["day_of_month"] = df["date"].dt.day
    feat["trend_idx"] = np.arange(len(df), dtype=float)
    return feat


FEATURE_COLS = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "rolling_mean_7",
    "rolling_std_7",
    "rolling_mean_14",
    "day_of_week",
    "is_weekend",
    "month",
    "day_of_month",
    "trend_idx",
]


def _compute_smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = np.abs(y_true) + np.abs(y_pred)
    mask = denom > 0
    if not np.any(mask):
        return 0.0
    return float(np.mean(200.0 * np.abs(y_true[mask] - y_pred[mask]) / denom[mask]))


def generate_product_forecast(user_id: int, product_id: int, horizon_days: int = 30) -> Forecast:
    product = Product.query.filter_by(id=product_id, user_id=user_id).first()
    if not product:
        raise ValueError("Product not found")

    df, non_zero_days = _build_daily_series(user_id, product_id)
    total_days = len(df)
    lead_time = product.supplier_rel.lead_time_days if product.supplier_rel else 5
    pending_po = _get_pending_po_qty(user_id, product_id)

    historical_tail = df.tail(60)
    historical_series = [
        {"date": row["date"].strftime("%Y-%m-%d"), "actual": round(float(row["qty"]), 2)}
        for _, row in historical_tail.iterrows()
    ]

    # Case 1: Insufficient data (< 14 days span or < 5 active sales days)
    if total_days < 14 or non_zero_days < 5:
        avg_daily = float(df["qty"].mean()) if total_days > 0 else 0.0
        last_date = df["date"].max() if total_days > 0 else pd.Timestamp(_utcnow().date())

        daily_preds = []
        for i in range(1, horizon_days + 1):
            d = last_date + timedelta(days=i)
            daily_preds.append({
                "date": d.strftime("%Y-%m-%d"),
                "predicted": round(avg_daily, 2),
                "baseline": round(avg_daily, 2),
            })

        pred_7d = sum(p["predicted"] for p in daily_preds[:7])
        pred_30d = sum(p["predicted"] for p in daily_preds[:30])
        lead_demand = avg_daily * lead_time
        reorder_qty = max(0, round(lead_demand + product.min_stock_threshold - product.current_stock - pending_po))

        explanation = (
            f"Insufficient historical sales data ({total_days} days span, {non_zero_days} active sales days). "
            f"At least 14 days and 5 active sales days are required for reliable ML evaluation; "
            f"at least 30 days and 8 active sales days are needed for Random Forest regression. "
            f"Using simple historical average ({avg_daily:.2f} units/day) as a preliminary baseline."
        )

        forecast = Forecast(
            user_id=user_id,
            product_id=product_id,
            model_type="moving_average_baseline",
            horizon_days=horizon_days,
            predicted_7d_demand=round(pred_7d, 2),
            predicted_30d_demand=round(pred_30d, 2),
            daily_predictions_json=json.dumps(daily_preds),
            historical_series_json=json.dumps(historical_series),
            mae=None,
            rmse=None,
            mape=None,
            baseline_mae=None,
            baseline_rmse=None,
            training_days=total_days,
            data_sufficient=False,
            explanation=explanation,
            recommended_reorder_qty=reorder_qty,
        )
        db.session.add(forecast)
        db.session.commit()
        return forecast

    # Case 2: Moderate data (14-29 days or 5-7 active days) -> evaluated Moving Average baseline
    if total_days < 30 or non_zero_days < 8:
        split_idx = max(7, int(total_days * 0.8))
        rolling_pred = df["qty"].shift(1).rolling(window=7, min_periods=1).mean().fillna(df["qty"].mean())
        y_test = df["qty"].iloc[split_idx:].values
        y_base = rolling_pred.iloc[split_idx:].values

        base_mae = float(mean_absolute_error(y_test, y_base))
        base_rmse = float(math.sqrt(mean_squared_error(y_test, y_base)))
        smape = _compute_smape(y_test, y_base)

        avg_7 = float(df["qty"].tail(7).mean())
        last_date = df["date"].max()
        daily_preds = []
        for i in range(1, horizon_days + 1):
            d = last_date + timedelta(days=i)
            daily_preds.append({
                "date": d.strftime("%Y-%m-%d"),
                "predicted": round(avg_7, 2),
                "baseline": round(avg_7, 2),
            })

        pred_7d = sum(p["predicted"] for p in daily_preds[:7])
        pred_30d = sum(p["predicted"] for p in daily_preds[:30])
        daily_std = float(df["qty"].tail(14).std() or 0.0)
        safety = max(product.min_stock_threshold, round(1.5 * daily_std * math.sqrt(lead_time)))
        reorder_qty = max(0, round(avg_7 * lead_time + safety - product.current_stock - pending_po))

        explanation = (
            f"7-Day Moving Average baseline evaluated chronologically on {len(y_test)} holdout days "
            f"({total_days} total days, {non_zero_days} active sales days). "
            f"Random Forest requires >= 30 days and >= 8 active sales days."
        )

        forecast = Forecast(
            user_id=user_id,
            product_id=product_id,
            model_type="moving_average_baseline",
            horizon_days=horizon_days,
            predicted_7d_demand=round(pred_7d, 2),
            predicted_30d_demand=round(pred_30d, 2),
            daily_predictions_json=json.dumps(daily_preds),
            historical_series_json=json.dumps(historical_series),
            mae=round(base_mae, 3),
            rmse=round(base_rmse, 3),
            mape=round(smape, 2),
            baseline_mae=round(base_mae, 3),
            baseline_rmse=round(base_rmse, 3),
            training_days=total_days,
            data_sufficient=True,
            explanation=explanation,
            recommended_reorder_qty=reorder_qty,
        )
        db.session.add(forecast)
        db.session.commit()
        return forecast

    # Case 3: Sufficient history (>= 30 days & >= 8 active sales days) -> Random Forest vs 7-day Moving Average
    features = _build_features(df)
    valid_df = df.iloc[7:].copy()
    valid_feat = features.iloc[7:].copy()

    n_valid = len(valid_df)
    test_size = max(7, int(n_valid * 0.2))
    split_idx = n_valid - test_size

    X_train = valid_feat[FEATURE_COLS].iloc[:split_idx]
    y_train = valid_df["qty"].iloc[:split_idx].values
    X_test = valid_feat[FEATURE_COLS].iloc[split_idx:]
    y_test = valid_df["qty"].iloc[split_idx:].values

    # Baseline on test split: 7-day rolling mean
    y_base_test = valid_feat["rolling_mean_7"].iloc[split_idx:].values
    base_mae = float(mean_absolute_error(y_test, y_base_test))
    base_rmse = float(math.sqrt(mean_squared_error(y_test, y_base_test)))

    rf = RandomForestRegressor(
        n_estimators=120,
        max_depth=8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=1,
    )
    rf.fit(X_train, y_train)
    y_rf_test = np.clip(rf.predict(X_test), 0, None)

    rf_mae = float(mean_absolute_error(y_test, y_rf_test))
    rf_rmse = float(math.sqrt(mean_squared_error(y_test, y_rf_test)))
    rf_smape = _compute_smape(y_test, y_rf_test)

    # Refit on all valid data for future recursive predictions
    rf_full = RandomForestRegressor(
        n_estimators=120,
        max_depth=8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=1,
    )
    rf_full.fit(valid_feat[FEATURE_COLS], valid_df["qty"].values)

    history_qty = list(df["qty"].values)
    last_date = df["date"].max()
    base_avg_7 = float(np.mean(history_qty[-7:]))
    daily_preds = []

    for step in range(1, horizon_days + 1):
        next_date = last_date + timedelta(days=step)
        n_hist = len(history_qty)
        row_feat = pd.DataFrame([{
            "lag_1": history_qty[-1],
            "lag_2": history_qty[-2] if n_hist >= 2 else history_qty[-1],
            "lag_3": history_qty[-3] if n_hist >= 3 else history_qty[-1],
            "lag_7": history_qty[-7] if n_hist >= 7 else history_qty[0],
            "rolling_mean_7": float(np.mean(history_qty[-7:])),
            "rolling_std_7": float(np.std(history_qty[-7:], ddof=1)) if n_hist >= 7 else 0.0,
            "rolling_mean_14": float(np.mean(history_qty[-14:])),
            "day_of_week": next_date.dayofweek,
            "is_weekend": 1 if next_date.dayofweek >= 5 else 0,
            "month": next_date.month,
            "day_of_month": next_date.day,
            "trend_idx": float(total_days + step - 1),
        }])
        pred_val = float(max(0.0, rf_full.predict(row_feat)[0]))
        history_qty.append(pred_val)
        daily_preds.append({
            "date": next_date.strftime("%Y-%m-%d"),
            "predicted": round(pred_val, 2),
            "baseline": round(base_avg_7, 2),
        })

    pred_7d = sum(p["predicted"] for p in daily_preds[:7])
    pred_30d = sum(p["predicted"] for p in daily_preds[:30])

    # Reorder calculation: predicted demand during lead time + safety stock - current stock - pending PO
    avg_daily_pred = pred_30d / 30.0
    lead_time_demand = avg_daily_pred * lead_time
    daily_std = float(df["qty"].tail(30).std() or 0.0)
    safety_stock = max(product.min_stock_threshold, round(1.5 * daily_std * math.sqrt(lead_time)))
    reorder_qty = max(0, round(lead_time_demand + safety_stock - product.current_stock - pending_po))

    improvement = ""
    if base_mae > 0:
        pct = ((base_mae - rf_mae) / base_mae) * 100.0
        if pct >= 0:
            improvement = f"Random Forest outperformed 7-day Moving Average baseline by {pct:.1f}% on MAE."
        else:
            improvement = f"7-day Moving Average baseline had slightly lower MAE ({base_mae:.2f} vs {rf_mae:.2f}) on this series."

    explanation = (
        f"Random Forest Regressor trained on {len(X_train)} days and evaluated chronologically on {len(X_test)} holdout days "
        f"using lagged sales (1,2,3,7d), 7d/14d rolling averages, and calendar features. {improvement}"
    )

    forecast = Forecast(
        user_id=user_id,
        product_id=product_id,
        model_type="random_forest",
        horizon_days=horizon_days,
        predicted_7d_demand=round(pred_7d, 2),
        predicted_30d_demand=round(pred_30d, 2),
        daily_predictions_json=json.dumps(daily_preds),
        historical_series_json=json.dumps(historical_series),
        mae=round(rf_mae, 3),
        rmse=round(rf_rmse, 3),
        mape=round(rf_smape, 2),
        baseline_mae=round(base_mae, 3),
        baseline_rmse=round(base_rmse, 3),
        training_days=total_days,
        data_sufficient=True,
        explanation=explanation,
        recommended_reorder_qty=reorder_qty,
    )
    db.session.add(forecast)
    db.session.commit()
    return forecast
