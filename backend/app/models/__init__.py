from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from app.models.user import User
from app.models.category import Category
from app.models.supplier import Supplier
from app.models.product import Product
from app.models.sale import Sale, SaleItem
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.forecast import Forecast
from app.models.stock_alert import StockAlert

__all__ = [
    "db",
    "User",
    "Category",
    "Supplier",
    "Product",
    "Sale",
    "SaleItem",
    "InventoryTransaction",
    "PurchaseOrder",
    "PurchaseOrderItem",
    "Forecast",
    "StockAlert",
]
