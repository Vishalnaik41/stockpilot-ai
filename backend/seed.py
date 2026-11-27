import argparse
import random
from datetime import datetime, timedelta, timezone

from app import create_app
from app.models import (
    db,
    User,
    Category,
    Supplier,
    Product,
    Sale,
    SaleItem,
    InventoryTransaction,
    PurchaseOrder,
    PurchaseOrderItem,
)
from app.utils.auth import hash_password
from app.services.alert_service import sync_all_alerts_for_user
from app.ml.forecaster import generate_product_forecast


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


CATEGORIES = [
    ("Electronics", "Consumer electronics, monitors, and peripherals"),
    ("Office Supplies", "Everyday office hardware and stationery"),
    ("Smart Home", "Connected home automation devices and sensors"),
    ("Networking", "Routers, switches, and enterprise Wi-Fi gear"),
    ("Accessories", "Cables, docks, stands, and protective cases"),
    ("Storage & Media", "External SSDs, NAS drives, and memory cards"),
]

SUPPLIERS = [
    ("Elena Vance", "Apex Tech Distributors", "elena@apextech-demo.example", "+1-415-555-0141", "480 Howard St, San Francisco, CA", 4),
    ("Marcus Thorne", "Pacific Supply Co.", "marcus@pacificsupply-demo.example", "+1-206-555-0182", "1200 5th Ave, Seattle, WA", 6),
    ("Priya Kapoor", "NexGen Components Ltd.", "priya@nexgen-demo.example", "+1-512-555-0193", "700 Congress Ave, Austin, TX", 5),
    ("David Lindqvist", "Nordic Logistics Group", "david@nordic-demo.example", "+1-312-555-0164", "233 S Wacker Dr, Chicago, IL", 7),
    ("Sofia Alvarez", "Vanguard Wholesale Inc.", "sofia@vanguard-demo.example", "+1-646-555-0125", "350 Hudson St, New York, NY", 3),
]

# (sku, name, cat_idx, sup_idx, purchase, selling, stock, min_t, max_t, velocity_profile)
# velocity_profile: "fast", "steady", "seasonal", "slow"
PRODUCTS = [
    ("SP-ELEC-101", "ProBook 4K USB-C Monitor 27\"", 0, 0, 240.00, 389.00, 18, 12, 80, "fast"),
    ("SP-ELEC-102", "AeroKey Mechanical Keyboard", 0, 0, 52.00, 109.00, 7, 15, 120, "fast"),
    ("SP-ELEC-103", "Precision Wireless Mouse Pro", 0, 1, 24.00, 59.00, 64, 20, 150, "fast"),
    ("SP-ELEC-104", "StudioCam 4K Webcam", 0, 0, 48.00, 99.00, 0, 10, 90, "steady"),
    ("SP-ELEC-105", "NoiseCancel ANC Headset", 0, 4, 78.00, 159.00, 29, 12, 100, "steady"),
    ("SP-OFF-201", "ErgoLift Aluminum Laptop Stand", 1, 1, 18.00, 45.00, 82, 20, 160, "fast"),
    ("SP-OFF-202", "LED Architect Desk Lamp", 1, 1, 22.00, 54.00, 9, 12, 100, "steady"),
    ("SP-OFF-203", "Smart Whiteboard Marker Kit", 1, 4, 6.50, 18.00, 245, 25, 180, "slow"),
    ("SP-OFF-204", "Mesh Lumbar Support Cushion", 1, 1, 16.00, 39.00, 34, 10, 90, "steady"),
    ("SP-OFF-205", "Thermal Label Printer Mini", 1, 3, 42.00, 89.00, 5, 10, 70, "steady"),
    ("SP-SMH-301", "Matter Smart Plug 4-Pack", 2, 2, 19.00, 44.00, 55, 18, 140, "fast"),
    ("SP-SMH-302", "TempSense Wi-Fi Room Sensor", 2, 2, 14.00, 34.00, 11, 15, 100, "steady"),
    ("SP-SMH-303", "Smart Motion Floodlight", 2, 2, 36.00, 79.00, 0, 8, 60, "steady"),
    ("SP-SMH-304", "Smart Doorbell Cam HD", 2, 0, 68.00, 139.00, 22, 10, 75, "seasonal"),
    ("SP-NET-401", "Tri-Band Wi-Fi 6E Mesh Router", 3, 2, 115.00, 229.00, 16, 10, 65, "steady"),
    ("SP-NET-402", "8-Port Gigabit PoE+ Switch", 3, 2, 54.00, 119.00, 28, 8, 70, "steady"),
    ("SP-NET-403", "Cat6A Shielded Patch Cable 10ft", 3, 4, 4.50, 14.00, 190, 40, 250, "fast"),
    ("SP-NET-404", "Dual-WAN Business VPN Gateway", 3, 3, 145.00, 289.00, 4, 6, 40, "slow"),
    ("SP-ACC-501", "Thunderbolt 4 11-in-1 Dock", 4, 0, 88.00, 179.00, 14, 15, 90, "fast"),
    ("SP-ACC-502", "Braided USB-C 100W Cable 2m", 4, 4, 5.00, 19.00, 115, 30, 220, "fast"),
    ("SP-ACC-503", "140W GaN 3-Port Fast Charger", 4, 0, 34.00, 79.00, 8, 15, 100, "fast"),
    ("SP-ACC-504", "Hardshell Laptop Sleeve 16\"", 4, 1, 11.00, 29.00, 165, 20, 120, "slow"),
    ("SP-STR-601", "NVMe Portable SSD 2TB", 5, 3, 92.00, 169.00, 31, 12, 100, "fast"),
    ("SP-STR-602", "Enterprise NAS HDD 8TB", 5, 3, 138.00, 239.00, 6, 8, 50, "steady"),
    ("SP-STR-603", "UHS-II SDXC Card 256GB", 5, 3, 21.00, 49.00, 48, 15, 120, "steady"),
    ("SP-STR-604", "USB-C Dual-Bay Drive Dock", 5, 4, 29.00, 64.00, 42, 10, 80, "slow"),
]


def seed_database(reset: bool = False):
    app = create_app()
    with app.app_context():
        if reset:
            db.drop_all()
            db.create_all()

        existing = User.query.filter_by(email="demo@stockpilot.ai").first()
        if existing and not reset:
            print("Database already seeded. Run with --reset to recreate demo data.")
            return

        rng = random.Random(42)

        demo_user = User(
            name="Alex Rivera (Demo Owner)",
            email="demo@stockpilot.ai",
            company_name="StockPilot Retail & Supply (Demo)",
            password_hash=hash_password("StockPilot!2026"),
            role="owner",
            is_demo=True,
        )
        second_user = User(
            name="Jordan Lee",
            email="jordan@stockpilot.ai",
            company_name="Lee Hardware Group",
            password_hash=hash_password("StockPilot!2026"),
            role="owner",
            is_demo=True,
        )
        db.session.add_all([demo_user, second_user])
        db.session.flush()

        # Seed Categories
        cat_objs = []
        for name, desc in CATEGORIES:
            c = Category(user_id=demo_user.id, name=name, description=desc)
            db.session.add(c)
            cat_objs.append(c)
        db.session.flush()

        # Seed Suppliers
        sup_objs = []
        for name, company, email, phone, addr, lead in SUPPLIERS:
            s = Supplier(
                user_id=demo_user.id,
                name=name,
                company_name=company,
                email=email,
                phone=phone,
                address=addr,
                lead_time_days=lead,
                is_demo=True,
            )
            db.session.add(s)
            sup_objs.append(s)
        db.session.flush()

        # Seed 26 Products
        prod_objs = []
        prod_profiles = {}
        now = utcnow()
        for sku, name, cat_idx, sup_idx, pur, sell, stock, min_t, max_t, profile in PRODUCTS:
            p = Product(
                user_id=demo_user.id,
                sku=sku,
                name=name,
                category_id=cat_objs[cat_idx].id,
                supplier_id=sup_objs[sup_idx].id,
                description=f"Synthetic demo SKU: {name} supplied by {sup_objs[sup_idx].company_name}.",
                purchase_price=pur,
                selling_price=sell,
                current_stock=stock,
                min_stock_threshold=min_t,
                max_stock_threshold=max_t,
                is_demo=True,
                created_at=now - timedelta(days=95),
            )
            db.session.add(p)
            prod_objs.append(p)
        db.session.flush()

        for p, spec in zip(prod_objs, PRODUCTS):
            prod_profiles[p.id] = spec[9]
            db.session.add(InventoryTransaction(
                user_id=demo_user.id,
                product_id=p.id,
                transaction_type="stock_in",
                quantity_change=max(p.current_stock + 40, 20),
                previous_stock=0,
                new_stock=max(p.current_stock + 40, 20),
                unit_cost=p.purchase_price,
                reference_type="manual",
                notes="Synthetic demo opening inventory",
                is_demo=True,
                created_at=now - timedelta(days=90),
            ))

        # Seed 135+ historical sales over the last 90 days for ML training
        customers = [
            ("Summit Enterprises", "purchasing@summit-demo.example"),
            ("BrightPath Studios", "ops@brightpath-demo.example"),
            ("Harborview Medical", "supply@harborview-demo.example"),
            ("Vertex Coworking", "admin@vertex-demo.example"),
            ("Walk-in Retail", None),
            ("Cedar Creek School", "it@cedarcreek-demo.example"),
        ]

        sale_counter = 1001
        for days_ago in range(89, -1, -1):
            sale_day = now - timedelta(days=days_ago)
            dow = sale_day.weekday()
            # Higher sales on Tue-Fri, moderate Mon/Sat, lower Sun
            base_orders = 2 if dow < 5 else 1
            if dow in (2, 4):
                base_orders += 1

            for _ in range(base_orders):
                cust_name, cust_email = rng.choice(customers)
                sale = Sale(
                    user_id=demo_user.id,
                    sale_number=f"SL-{sale_counter}",
                    customer_name=cust_name,
                    customer_email=cust_email,
                    status="completed",
                    notes="Synthetic historical demo sale",
                    sale_date=sale_day.replace(hour=rng.randint(9, 17), minute=rng.randint(0, 59)),
                    is_demo=True,
                    created_at=sale_day,
                )
                sale_counter += 1
                db.session.add(sale)
                db.session.flush()

                num_items = rng.randint(1, 3)
                chosen_prods = rng.sample(prod_objs, num_items)
                total_amt = 0.0
                total_cost = 0.0

                for prod in chosen_prods:
                    profile = prod_profiles[prod.id]
                    if profile == "fast":
                        qty = rng.randint(2, 6) + (1 if dow in (2, 3, 4) else 0)
                    elif profile == "steady":
                        qty = rng.randint(1, 3)
                    elif profile == "seasonal":
                        qty = rng.randint(1, 4) if days_ago < 30 else rng.randint(1, 2)
                    else:
                        qty = 1

                    sub = round(qty * prod.selling_price, 2)
                    c_sub = round(qty * prod.purchase_price, 2)
                    total_amt += sub
                    total_cost += c_sub

                    db.session.add(SaleItem(
                        sale_id=sale.id,
                        product_id=prod.id,
                        quantity=qty,
                        unit_price=prod.selling_price,
                        unit_cost=prod.purchase_price,
                        subtotal=sub,
                        created_at=sale.sale_date,
                    ))

                sale.total_amount = round(total_amt, 2)
                sale.total_cost = round(total_cost, 2)
                sale.profit = round(total_amt - total_cost, 2)

        # Seed Purchase Orders
        po1 = PurchaseOrder(
            user_id=demo_user.id,
            po_number="PO-1001",
            supplier_id=sup_objs[0].id,
            status="ordered",
            total_cost=1200.0,
            expected_date=now + timedelta(days=3),
            notes="Restock low-stock keyboards & webcams",
            is_demo=True,
        )
        db.session.add(po1)
        db.session.flush()
        db.session.add(PurchaseOrderItem(
            purchase_order_id=po1.id,
            product_id=prod_objs[1].id,
            quantity=15,
            unit_cost=prod_objs[1].purchase_price,
            subtotal=round(15 * prod_objs[1].purchase_price, 2),
        ))

        po2 = PurchaseOrder(
            user_id=demo_user.id,
            po_number="PO-1002",
            supplier_id=sup_objs[2].id,
            status="received",
            total_cost=950.0,
            received_date=now - timedelta(days=5),
            notes="Monthly smart home restock",
            is_demo=True,
        )
        db.session.add(po2)
        db.session.flush()
        db.session.add(PurchaseOrderItem(
            purchase_order_id=po2.id,
            product_id=prod_objs[10].id,
            quantity=50,
            unit_cost=prod_objs[10].purchase_price,
            subtotal=round(50 * prod_objs[10].purchase_price, 2),
        ))

        # Seed one product for second_user to prove isolation
        c2 = Category(user_id=second_user.id, name="Hardware")
        db.session.add(c2)
        db.session.flush()
        db.session.add(Product(
            user_id=second_user.id,
            sku="LEE-001",
            name="Lee Private Steel Bolt Kit",
            category_id=c2.id,
            purchase_price=10.0,
            selling_price=24.0,
            current_stock=50,
            min_stock_threshold=10,
            is_demo=True,
        ))

        db.session.commit()

        # Generate initial ML forecasts for top 8 products & sync alerts
        for p in prod_objs[:8]:
            generate_product_forecast(demo_user.id, p.id, horizon_days=30)

        sync_all_alerts_for_user(demo_user.id)

        print("StockPilot AI database seeded successfully (synthetic demo dataset).")
        print("Demo Owner Login  -> demo@stockpilot.ai / StockPilot!2026")
        print("Second User Login -> jordan@stockpilot.ai / StockPilot!2026")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Drop and recreate tables before seeding")
    args = parser.parse_args()
    seed_database(reset=args.reset)
