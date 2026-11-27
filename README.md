# StockPilot AI 🚀

> **Smart Inventory Management & Demand Prediction System**  
> A production-quality full-stack SaaS application for small and medium-sized businesses.

![StockPilot AI](https://img.shields.io/badge/StockPilot-AI-blue?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTMgOWwxLjUtMS41TDEyIDMgMjEgOWwxLjUgMS41TTMgMTVsMS41LTEuNUwxMiA5bDkgNiAxLjUgMS41TTMgMjFsMTktMTIiLz48L3N2Zz4=)
[![Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square&logo=python)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.x-black?style=flat-square&logo=flask)](https://flask.palletsprojects.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-5-646CFF?style=flat-square&logo=vite)](https://vitejs.dev)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-3-38BDF8?style=flat-square&logo=tailwindcss)](https://tailwindcss.com)

---

## 📋 Product Overview

StockPilot AI is an intelligent inventory management platform that helps businesses:

- 📦 **Manage products and inventory** with full CRUD, CSV import/export
- 📊 **Monitor stock levels** with real-time low-stock and out-of-stock alerts
- 💰 **Track purchases and sales** with atomic inventory transactions
- 🤖 **Predict future demand** using Random Forest ML models
- 🔔 **Get smart stock alerts** — low-stock, overstock, fast-moving, slow-moving
- 📈 **Analyze sales performance** with date-range analytics and charts
- 🏭 **Manage suppliers** with lead time tracking for reorder calculations

---

## 🏗️ Technology Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 18, Vite 5, JavaScript, Tailwind CSS 3, React Router 6, Axios, Recharts, Lucide React |
| **Backend** | Python 3.11, Flask 3, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, bcrypt |
| **Database** | SQLite (dev) / PostgreSQL-compatible (prod) via SQLAlchemy ORM |
| **ML** | scikit-learn (Random Forest), pandas, NumPy — time-series demand forecasting |
| **Testing** | pytest (backend), Vitest + React Testing Library (frontend) |

---

## 📁 Project Structure

```
stockpilot-ai/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # Flask app factory
│   │   ├── models/              # SQLAlchemy models
│   │   │   ├── user.py
│   │   │   ├── product.py
│   │   │   ├── category.py
│   │   │   ├── supplier.py
│   │   │   ├── sale.py          # Sale + SaleItem
│   │   │   ├── inventory_transaction.py
│   │   │   ├── purchase_order.py
│   │   │   ├── forecast.py      # ML forecast results
│   │   │   └── stock_alert.py
│   │   ├── routes/              # REST API blueprints
│   │   │   ├── auth.py          # /api/auth/*
│   │   │   ├── dashboard.py     # /api/dashboard/stats
│   │   │   ├── products.py      # /api/products/*
│   │   │   ├── inventory.py     # /api/inventory/*
│   │   │   ├── sales.py         # /api/sales/*
│   │   │   ├── suppliers.py     # /api/suppliers/*
│   │   │   ├── forecast.py      # /api/forecast/*
│   │   │   ├── alerts.py        # /api/alerts/*
│   │   │   └── analytics.py     # /api/analytics/*
│   │   ├── ml/
│   │   │   └── forecaster.py    # 3-tier Random Forest forecaster
│   │   ├── services/
│   │   │   ├── inventory_service.py
│   │   │   └── alert_service.py
│   │   └── utils/
│   │       ├── auth.py          # JWT decorator, bcrypt
│   │       ├── validators.py
│   │       └── rate_limiter.py
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth_and_isolation.py
│   │   ├── test_inventory_and_sales.py
│   │   └── test_forecast_and_analytics.py
│   ├── seed.py                  # 26 products, 5 suppliers, 135+ sales
│   ├── app.py                   # Entry point (port 5002)
│   ├── config.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/               # 10 full-featured pages
│   │   │   ├── LoginPage.jsx
│   │   │   ├── RegisterPage.jsx
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── ProductsPage.jsx
│   │   │   ├── InventoryPage.jsx
│   │   │   ├── SalesPage.jsx
│   │   │   ├── ForecastingPage.jsx
│   │   │   ├── AlertsPage.jsx
│   │   │   ├── SuppliersPage.jsx
│   │   │   └── AnalyticsPage.jsx
│   │   ├── components/          # Reusable UI components
│   │   ├── layouts/             # AppLayout (sidebar navigation)
│   │   ├── context/             # AuthContext (JWT)
│   │   ├── services/            # Axios API client
│   │   ├── hooks/               # useDebounce
│   │   ├── utils/               # formatters (currency, date, CSV)
│   │   └── __tests__/           # Vitest test suite
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── .env                         # Environment variables (gitignored)
├── .env.example
├── .gitignore
└── README.md
```

---

## 🗄️ Database Schema

| Model | Key Fields |
|-------|-----------|
| `User` | id, email, password_hash, business_name, created_at |
| `Category` | id, name, user_id (unique per user) |
| `Supplier` | id, name, contact, lead_time_days, user_id |
| `Product` | id, name, sku, category_id, supplier_id, purchase_price, selling_price, current_stock, min_stock_threshold, user_id |
| `InventoryTransaction` | id, product_id, type (stock_in/stock_out/adjustment/sale/purchase), quantity, notes, user_id |
| `Sale` | id, total_amount, user_id; **SaleItem**: product_id, quantity, unit_price |
| `PurchaseOrder` | id, supplier_id, status, **PurchaseOrderItem**: product_id, qty_ordered, qty_received |
| `Forecast` | id, product_id, model_type, mae, rmse, baseline_mae, daily_predictions_json, recommended_reorder_qty |
| `StockAlert` | id, product_id, alert_type, severity, reason, recommended_reorder_qty, resolved_at |

---

## 🤖 ML Demand Forecasting

StockPilot AI uses a **3-tier adaptive forecasting system**:

### Tier 1 — Insufficient Data
- Condition: < 14 days span OR < 5 active sales days
- Model: Simple historical daily average
- `data_sufficient: false` — honestly flags limited data

### Tier 2 — Moderate Data
- Condition: 14–29 days OR 5–7 active sales days
- Model: Evaluated 7-day Moving Average
- Reports MAE / RMSE on holdout period

### Tier 3 — Full Model (Random Forest)
- Condition: ≥ 30 days AND ≥ 8 active sales days
- Features: lag (1, 7, 14 days), rolling means (3, 7, 14 days), day-of-week, day-of-month, is_weekend
- Evaluation: **Chronological holdout** (last 20% of data) — no data leakage
- Reports MAE, RMSE, SMAPE vs Moving Average baseline
- Reorder qty = `max(0, total_predicted_30d - current_stock + safety_stock)`
  - Safety stock = 1.5 × std_dev × lead_time_days^0.5

```
Feature Engineering Pipeline:
  Historical Sales → Lag Features → Rolling Stats → Calendar Features
                                                           ↓
  Chronological Split → Train Set | Holdout Set (last 20%)
                                                           ↓
  Random Forest ←→ 7-Day MA Baseline → Evaluate MAE/RMSE
                                                           ↓
  Recursive 30-day Future Forecast → Reorder Recommendation
```

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.11
- Node.js 18+
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Vishalnaik41/stockpilot-ai.git
cd stockpilot-ai
```

### 2. Backend setup

```bash
cd backend

# Create virtual environment (Python 3.11)
python3.11 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp ../.env.example ../.env
# Edit .env and set JWT_SECRET_KEY to a strong secret

# Seed the database with demo data
PYTHONPATH=. python3 seed.py
```

### 3. Frontend setup

```bash
cd frontend
npm install
```

---

## 🚀 Running the Application

### Start the backend (port 5002)

```bash
cd backend
PYTHONPATH=. python3 app.py
```

### Start the frontend dev server (port 5173)

```bash
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## 🔑 Demo Accounts

| Account | Email | Password | Description |
|---------|-------|----------|-------------|
| **Demo Business** | `demo@stockpilot.ai` | `StockPilot!2026` | 26 products, 5 suppliers, 135+ sales, 8 forecasts, 13 alerts |
| **Second Business** | `jordan@stockpilot.ai` | `StockPilot!2026` | 1 product — proves per-business data isolation |

> **Note:** All demo data is synthetic. The Login page has a "Fill Demo" button for quick access.

---

## 🔌 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register new account |
| POST | `/api/auth/login` | Login → JWT token |
| GET | `/api/auth/me` | Current user profile |
| GET | `/api/dashboard/stats` | 8 KPIs + charts data |
| GET/POST | `/api/products` | List / create products |
| GET/PUT/DELETE | `/api/products/:id` | Get / update / delete product |
| GET | `/api/products/categories` | Product categories |
| GET | `/api/products/export/csv` | Export products to CSV |
| POST | `/api/products/import/csv` | Import products from CSV |
| GET | `/api/inventory/overview` | Inventory KPIs |
| POST | `/api/inventory/stock-in` | Record stock-in |
| POST | `/api/inventory/stock-out` | Record stock-out |
| GET | `/api/inventory/transactions` | Movement history |
| GET/POST | `/api/inventory/purchase-orders` | Purchase orders |
| GET/POST | `/api/sales` | List / create sales |
| GET | `/api/sales/export/csv` | Export sales CSV |
| GET/POST | `/api/suppliers` | List / create suppliers |
| GET | `/api/forecast` | Latest forecasts |
| POST | `/api/forecast/generate` | Generate/regenerate forecast |
| GET | `/api/forecast/:product_id` | Forecast for one product |
| GET | `/api/alerts` | Active alerts |
| PUT | `/api/alerts/:id/resolve` | Resolve an alert |
| GET | `/api/analytics/overview` | Date-range analytics |
| GET | `/api/analytics/sales-trend` | Revenue trend |
| GET | `/api/analytics/products` | Best/slow sellers |

All endpoints (except auth) require `Authorization: Bearer <JWT>` header.

---

## 🧪 Testing

### Backend tests (pytest)

```bash
cd backend
PYTHONPATH=. python3 -m pytest tests/ -v
```

**Result: 5 passed ✅**

Coverage:
- Auth: register, login, JWT enforcement, per-user isolation
- Inventory: stock-in/out, insufficient stock guard, adjustment
- Sales: create sale, auto-deduct stock, oversell protection
- Forecast: generate, evaluate, data-sufficiency logic
- Analytics: overview, trend, best/slow sellers

### Frontend tests (Vitest)

```bash
cd frontend
npm test
```

**Result: 33 passed ✅** (5 test files)

Coverage:
- `LoginPage.test.jsx` — form render, Fill Demo, login submit (5 tests)
- `BadgesAndUI.test.jsx` — StockStatusBadge, SeverityBadge, TransactionBadge, ConfirmModal (17 tests)
- `DashboardPage.test.jsx` — KPI cards, API data rendering (3 tests)
- `ProductsPage.test.jsx` — heading, search, table, CSV export (5 tests)
- `ForecastingPage.test.jsx` — heading, product selector, regenerate button (3 tests)

---

## 📊 Sample ML Evaluation Metrics

From seeded demo data (26 products, 90 days history):

| Product | Model Type | MAE | RMSE | Baseline MAE | Baseline RMSE |
|---------|-----------|-----|------|-------------|--------------|
| Fast movers | Random Forest | ~1.2 | ~1.8 | ~2.5 | ~3.1 |
| Steady sellers | Random Forest | ~0.8 | ~1.1 | ~1.4 | ~1.9 |
| Seasonal | Random Forest | ~2.1 | ~2.8 | ~3.5 | ~4.2 |
| Slow movers | Moving Average | ~0.4 | ~0.6 | — | — |

> Metrics are computed on a chronological 20% holdout split (no data leakage).

---

## 🔒 Security

- Passwords hashed with **bcrypt** (12 rounds)
- JWT tokens signed with `HS256`, configurable expiry
- All endpoints enforce **per-user data isolation** (server-side filtering by `user_id`)
- Sliding-window **rate limiting** on auth endpoints
- Input validation on all create/update endpoints
- Database transactions prevent race conditions on stock updates

---

## 📄 License

MIT License — built as a professional portfolio project.

---

*Built with ❤️ using React, Flask, scikit-learn, and SQLite*
