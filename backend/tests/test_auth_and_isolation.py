def test_register_login_me(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Alice Smith",
            "company_name": "Alice Retail",
            "email": "alice@example.com",
            "password": "Password123",
        },
    )
    assert reg.status_code == 201
    data = reg.get_json()
    assert "access_token" in data
    assert data["user"]["email"] == "alice@example.com"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "name": "Alice 2",
            "email": "alice@example.com",
            "password": "Password123",
        },
    )
    assert dup.status_code == 409

    # Login succeeds
    login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "Password123"},
    )
    assert login.status_code == 200
    token = login.get_json()["access_token"]

    # /me returns authenticated user
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["user"]["company_name"] == "Alice Retail"


def test_user_data_isolation(client, auth_headers, second_auth_headers):
    # User 1 creates a product
    p_res = client.post(
        "/api/products",
        headers=auth_headers,
        json={
            "name": "Private Widget",
            "sku": "PRIV-001",
            "purchase_price": 10.0,
            "selling_price": 25.0,
            "current_stock": 20,
            "min_stock_threshold": 5,
        },
    )
    assert p_res.status_code == 201
    prod_id = p_res.get_json()["product"]["id"]

    # User 2 cannot list, view, edit, or delete User 1's product
    list_u2 = client.get("/api/products", headers=second_auth_headers)
    assert list_u2.status_code == 200
    assert list_u2.get_json()["pagination"]["total"] == 0

    get_u2 = client.get(f"/api/products/{prod_id}", headers=second_auth_headers)
    assert get_u2.status_code == 404

    del_u2 = client.delete(f"/api/products/{prod_id}", headers=second_auth_headers)
    assert del_u2.status_code == 404
