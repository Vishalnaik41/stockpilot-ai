from datetime import datetime, timedelta, timezone
from app.models import db, User, Product, Sale, SaleItem


def test_forecast_insufficient_and_sufficient_data(app, client, auth_headers):
    # Create product with no sales -> insufficient data message
    p_res = client.post(
        "/api/products",
        headers=auth_headers,
        json={
            "name": "Forecast Test Item",
            "sku": "FC-001",
            "purchase_price": 20.0,
            "selling_price": 50.0,
            "current_stock": 100,
            "min_stock_threshold": 10,
        },
    )
    prod_id = p_res.get_json()["product"]["id"]

    fc_low = client.post(
        "/api/forecast/generate",
        headers=auth_headers,
        json={"product_id": prod_id, "horizon_days": 30},
    )
    assert fc_low.status_code == 201
    fc_data = fc_low.get_json()["forecast"]
    assert fc_data["data_sufficient"] is False
    assert "Insufficient historical sales data" in fc_data["explanation"]

    # Insert 45 days of synthetic sales directly in DB for ML Random Forest evaluation
    with app.app_context():
        user = User.query.filter_by(email="owner@testcorp.com").first()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for day_offset in range(45, 0, -1):
            dt = now - timedelta(days=day_offset)
            qty = 3 + (day_offset % 4)
            sale = Sale(
                user_id=user.id,
                sale_number=f"SL-ML-{day_offset}",
                customer_name="History",
                total_amount=qty * 50.0,
                total_cost=qty * 20.0,
                profit=qty * 30.0,
                status="completed",
                sale_date=dt,
            )
            db.session.add(sale)
            db.session.flush()
            db.session.add(SaleItem(
                sale_id=sale.id,
                product_id=prod_id,
                quantity=qty,
                unit_price=50.0,
                unit_cost=20.0,
                subtotal=qty * 50.0,
            ))
        db.session.commit()

    fc_ml = client.post(
        "/api/forecast/generate",
        headers=auth_headers,
        json={"product_id": prod_id, "horizon_days": 30},
    )
    assert fc_ml.status_code == 201
    ml_data = fc_ml.get_json()["forecast"]
    assert ml_data["data_sufficient"] is True
    assert ml_data["model_type"] == "random_forest"
    assert ml_data["mae"] is not None
    assert ml_data["rmse"] is not None
    assert ml_data["baseline_mae"] is not None
    assert len(ml_data["daily_predictions"]) == 30
    assert ml_data["predicted_30d_demand"] > 0

    # Dashboard and Analytics endpoints return real aggregated values
    dash = client.get("/api/dashboard/stats", headers=auth_headers)
    assert dash.status_code == 200
    assert dash.get_json()["summary"]["total_sales"] == 45

    ana = client.get("/api/analytics/overview?days=60", headers=auth_headers)
    assert ana.status_code == 200
    assert ana.get_json()["overview"]["total_sales"] == 45
