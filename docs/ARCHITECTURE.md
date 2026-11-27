# StockPilot AI — Architecture Documentation

## System Architecture Overview

```mermaid
flowchart TD
    Browser["🌐 Browser\nReact 18 + Vite\nlocalhost:5174"]
    
    subgraph Frontend["Frontend — React SPA"]
        AuthCtx["AuthContext\nJWT + localStorage"]
        Router["React Router 6\n10 protected routes"]
        Pages["10 Pages\nDashboard • Products • Inventory\nSales • Forecasting • Alerts\nSuppliers • Analytics • Login • Register"]
        API["services/api.js\nAxios + JWT interceptor"]
    end

    subgraph Backend["Backend — Flask REST API (port 5002)"]
        Flask["Flask App Factory\napp/__init__.py"]
        
        subgraph Routes["Blueprints"]
            Auth["/api/auth"]
            Dash["/api/dashboard"]
            Prod["/api/products"]
            Inv["/api/inventory"]
            Sales["/api/sales"]
            Fore["/api/forecast"]
            Alert["/api/alerts"]
            Ana["/api/analytics"]
            Supp["/api/suppliers"]
        end
        
        subgraph Services["Services"]
            InvSvc["InventoryService\natomic stock updates"]
            AlertSvc["AlertService\nalert sync engine"]
        end
        
        subgraph ML["ML Layer"]
            Forecaster["Forecaster\n3-tier Random Forest\nvs MA baseline"]
        end
        
        subgraph Utils["Utilities"]
            AuthUtil["auth.py\nbcrypt + JWT decorator"]
            RateLimit["rate_limiter.py\nsliding window"]
            Validators["validators.py"]
        end
    end

    subgraph Database["Database — SQLite / PostgreSQL"]
        ORM["SQLAlchemy ORM"]
        Models["Models: User • Category • Supplier\nProduct • Sale • SaleItem\nInventoryTransaction\nPurchaseOrder • PurchaseOrderItem\nForecast • StockAlert"]
    end

    Browser --> Frontend
    API --> Flask
    Flask --> Routes
    Routes --> Services
    Routes --> ML
    Routes --> Utils
    Services --> ORM
    ML --> ORM
    ORM --> Models
```

---

## Database Entity-Relationship Diagram

```mermaid
erDiagram
    USER {
        int id PK
        string email UK
        string password_hash
        string business_name
        datetime created_at
    }

    CATEGORY {
        int id PK
        string name
        int user_id FK
    }

    SUPPLIER {
        int id PK
        string name
        string contact_email
        string contact_phone
        int lead_time_days
        int user_id FK
    }

    PRODUCT {
        int id PK
        string name
        string sku
        string description
        float purchase_price
        float selling_price
        int current_stock
        int min_stock_threshold
        int category_id FK
        int supplier_id FK
        int user_id FK
        datetime created_at
        datetime updated_at
    }

    SALE {
        int id PK
        float total_amount
        string notes
        int user_id FK
        datetime created_at
    }

    SALE_ITEM {
        int id PK
        int sale_id FK
        int product_id FK
        int quantity
        float unit_price
        float subtotal
    }

    INVENTORY_TRANSACTION {
        int id PK
        int product_id FK
        string type
        int quantity
        float unit_cost
        string notes
        int reference_id
        int user_id FK
        datetime created_at
    }

    PURCHASE_ORDER {
        int id PK
        int supplier_id FK
        string status
        datetime expected_date
        int user_id FK
        datetime created_at
    }

    PURCHASE_ORDER_ITEM {
        int id PK
        int purchase_order_id FK
        int product_id FK
        int qty_ordered
        int qty_received
        float unit_cost
    }

    FORECAST {
        int id PK
        int product_id FK
        string model_type
        bool data_sufficient
        float mae
        float rmse
        float smape
        float baseline_mae
        float baseline_rmse
        json daily_predictions_json
        int total_predicted_demand
        int recommended_reorder_qty
        datetime generated_at
    }

    STOCK_ALERT {
        int id PK
        int product_id FK
        string alert_type
        string severity
        string reason
        int recommended_reorder_qty
        datetime resolved_at
        int user_id FK
        datetime created_at
    }

    USER ||--o{ CATEGORY : owns
    USER ||--o{ SUPPLIER : manages
    USER ||--o{ PRODUCT : owns
    USER ||--o{ SALE : places
    USER ||--o{ INVENTORY_TRANSACTION : records
    USER ||--o{ PURCHASE_ORDER : creates
    USER ||--o{ STOCK_ALERT : receives
    CATEGORY ||--o{ PRODUCT : classifies
    SUPPLIER ||--o{ PRODUCT : supplies
    SUPPLIER ||--o{ PURCHASE_ORDER : fulfils
    PRODUCT ||--o{ SALE_ITEM : sold_in
    PRODUCT ||--o{ INVENTORY_TRANSACTION : tracked_by
    PRODUCT ||--o{ PURCHASE_ORDER_ITEM : ordered_in
    PRODUCT ||--|| FORECAST : has
    PRODUCT ||--o{ STOCK_ALERT : triggers
    SALE ||--|{ SALE_ITEM : contains
    PURCHASE_ORDER ||--|{ PURCHASE_ORDER_ITEM : contains
```

---

## ML Forecasting Pipeline

```mermaid
flowchart TD
    Start["Product selected for forecasting"]
    
    CheckData{"Historical data\ncheck"}
    
    Tier1["Tier 1 — Baseline\n< 14 days OR < 5 active days\nSimple daily average\ndata_sufficient = false"]
    
    Tier2["Tier 2 — Moving Average\n14–29 days OR 5–7 active days\n7-day rolling average\nMAE / RMSE computed"]
    
    Tier3["Tier 3 — Random Forest\n≥ 30 days AND ≥ 8 active days"]
    
    FeatEng["Feature Engineering\n• Lag: t-1, t-7, t-14\n• Rolling mean: 3d, 7d, 14d\n• Day of week, month\n• Is weekend"]
    
    Split["Chronological Split\n80% train | 20% holdout\n(no data leakage)"]
    
    Train["Train Random Forest\n100 estimators, min_samples_leaf=2"]
    
    Baseline["Train MA Baseline\n7-day rolling average"]
    
    Eval["Evaluate on Holdout\nMAE, RMSE, SMAPE\nfor both models"]
    
    Forecast["Recursive 30-day Forecast\nUpdate lag features each step"]
    
    Reorder["Reorder Recommendation\nreorder_qty = max(0,\n  total_30d_demand\n  - current_stock\n  + safety_stock)\nsafety_stock = 1.5 × σ × √lead_time"]
    
    Save["Save to Forecast table\nSync StockAlerts"]

    Start --> CheckData
    CheckData -->|"< 14d / < 5 days"| Tier1
    CheckData -->|"14–29d / 5–7 days"| Tier2
    CheckData -->|"≥ 30d AND ≥ 8 days"| Tier3
    Tier3 --> FeatEng
    FeatEng --> Split
    Split --> Train
    Split --> Baseline
    Train --> Eval
    Baseline --> Eval
    Eval --> Forecast
    Tier2 --> Forecast
    Tier1 --> Forecast
    Forecast --> Reorder
    Reorder --> Save
```

---

## Authentication Flow

```mermaid
sequenceDiagram
    participant UI as React Frontend
    participant API as Flask Backend
    participant DB as SQLite DB

    UI->>API: POST /api/auth/register (email, password, business_name)
    API->>DB: Hash password (bcrypt), INSERT User
    API-->>UI: 201 Created + access_token (JWT)

    UI->>UI: Store JWT in localStorage
    
    UI->>API: POST /api/auth/login (email, password)
    API->>DB: SELECT User WHERE email=...
    API->>API: bcrypt.verify(password, hash)
    API-->>UI: 200 OK + access_token

    UI->>API: GET /api/products (Authorization: Bearer <JWT>)
    API->>API: @auth_required decorator
    API->>API: Decode JWT → user_id
    API->>DB: SELECT products WHERE user_id=...
    API-->>UI: 200 OK + products (user-specific only)
```

---

## Inventory Transaction Flow

```mermaid
flowchart LR
    Sale["Record Sale"] --> InvSvc["InventoryService\ncreate_sale_transaction()"]
    StockIn["Stock-In"] --> InvSvc2["InventoryService\nadjust_product_stock()"]
    StockOut["Stock-Out"] --> InvSvc3["InventoryService\nadjust_product_stock()"]
    
    InvSvc --> TxnCheck{"Sufficient\nstock?"}
    TxnCheck -->|No| Err["InsufficientStockError\n400 Bad Request"]
    TxnCheck -->|Yes| Deduct["Deduct from current_stock"]
    Deduct --> LogTxn["INSERT InventoryTransaction\n(type=sale, qty, timestamp)"]
    LogTxn --> AlertSync["AlertService\nsync_alerts_for_product()"]
    AlertSync --> Done["Done — atomically committed"]
    
    InvSvc2 --> Add["Add to current_stock"]
    Add --> LogTxn2["INSERT InventoryTransaction\n(type=stock_in)"]
    LogTxn2 --> AlertSync
    
    InvSvc3 --> Check{"Sufficient?"}
    Check -->|No| Err
    Check -->|Yes| Deduct2["Deduct from current_stock"]
    Deduct2 --> LogTxn3["INSERT InventoryTransaction\n(type=stock_out)"]
    LogTxn3 --> AlertSync
```

---

## Alert Types

| Alert Type | Severity | Trigger Condition |
|-----------|----------|------------------|
| `out_of_stock` | Critical | `current_stock == 0` |
| `low_stock` | Warning | `0 < current_stock < min_stock_threshold` |
| `reorder_needed` | Warning | Stock < forecast demand over lead time |
| `overstock` | Info | `current_stock > 3 × min_stock_threshold` |
| `fast_moving` | Info | High sales velocity (top quartile) |
| `slow_moving` | Info | Low sales velocity (bottom quartile, > 7 days no sales) |

---

## Key Design Decisions

### 1. Per-User Data Isolation
Every database query filters by `user_id` from the JWT token. No shared data between businesses. Second user (`jordan@stockpilot.ai`) only sees their 1 product.

### 2. Atomic Stock Operations
`InventoryService` wraps all stock mutations in SQLAlchemy transactions. If any step fails (e.g., logging the transaction), the stock update is also rolled back.

### 3. Honest ML Evaluation
The forecaster explicitly reports when data is insufficient (`data_sufficient: false`). Random Forest models are only used when enough history exists, and all metrics are computed on a **chronological holdout** (not random split) to prevent leakage.

### 4. Alert Sync Pattern
Alerts are recomputed whenever stock changes (via `AlertService.sync_alerts_for_product()`). Stale alerts for the same product+type are replaced, keeping the alerts table clean.

### 5. PostgreSQL Compatibility
SQLAlchemy ORM ensures the same code works with PostgreSQL in production. Just change `DATABASE_URL` in `.env` from `sqlite:///stockpilot.db` to a Postgres URL.
