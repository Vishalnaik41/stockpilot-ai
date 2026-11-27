def test_product_stock_and_sales_flow(client, auth_headers):
    # Create supplier & product
    sup_res = client.post(
        "/api/suppliers",
        headers=auth_headers,
        json={
            "name": "Jane Doe",
            "company_name": "Acme Supply",
            "email": "jane@acme.com",
            "lead_time_days": 4,
        },
    )
    assert sup_res.status_code == 201
    sup_id = sup_res.get_json()["supplier"]["id"]

    prod_res = client.post(
        "/api/products",
        headers=auth_headers,
        json={
            "name": "USB-C Hub",
            "sku": "HUB-001",
            "category_name": "Accessories",
            "supplier_id": sup_id,
            "purchase_price": 15.0,
            "selling_price": 40.0,
            "current_stock": 12,
            "min_stock_threshold": 5,
        },
    )
    assert prod_res.status_code == 201
    prod_id = prod_res.get_json()["product"]["id"]

    # Stock-in +8 -> 20
    in_res = client.post(
        "/api/inventory/stock-in",
        headers=auth_headers,
        json={"product_id": prod_id, "quantity": 8, "notes": "Restock"},
    )
    assert in_res.status_code == 200
    assert in_res.get_json()["product"]["current_stock"] == 20

    # Stock-out > available rejected
    bad_out = client.post(
        "/api/inventory/stock-out",
        headers=auth_headers,
        json={"product_id": prod_id, "quantity": 25},
    )
    assert bad_out.status_code == 400

    # Record sale of 16 units -> stock drops to 4 (below min_stock_threshold=5)
    sale_res = client.post(
        "/api/sales",
        headers=auth_headers,
        json={
            "customer_name": "Acme Buyer",
            "items": [{"product_id": prod_id, "quantity": 16}],
        },
    )
    assert sale_res.status_code == 201
    sale = sale_res.get_json()["sale"]
    assert sale["total_amount"] == 640.0
    assert sale["profit"] == 400.0

    # Verify stock decreased
    prod_check = client.get(f"/api/products/{prod_id}", headers=auth_headers)
    assert prod_check.get_json()["product"]["current_stock"] == 4

    # Verify low_stock alert was generated automatically
    alerts_res = client.get("/api/alerts", headers=auth_headers)
    assert alerts_res.status_code == 200
    alerts = alerts_res.get_json()["alerts"]
    assert any(a["product_id"] == prod_id and a["alert_type"] == "low_stock" for a in alerts)

    # Attempting to sell more than 4 remaining units fails
    bad_sale = client.post(
        "/api/sales",
        headers=auth_headers,
        json={"items": [{"product_id": prod_id, "quantity": 10}]},
    )
    assert bad_sale.status_code == 400


def test_csv_import_and_export(client, auth_headers):
    csv_data = "sku,name,category,purchase_price,selling_price,current_stock,min_stock_threshold\nCSV-1,CSV Mouse,Electronics,10,25,30,5\n"
    imp = client.post(
        "/api/products/import",
        headers=auth_headers,
        json={"csv_content": csv_data},
    )
    assert imp.status_code == 200
    assert imp.get_json()["created"] == 1

    exp = client.get("/api/products/export", headers=auth_headers)
    assert exp.status_code == 200
    assert b"CSV-1" in exp.data
