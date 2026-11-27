import { useEffect, useState } from "react";
import { ArrowDownLeft, ArrowUpRight, CheckCircle2 } from "lucide-react";
import { inventoryAPI, productsAPI } from "../services/api";
import { formatCurrency, formatDateTime, formatNumber, getErrorMessage } from "../utils/formatters";
import { TransactionBadge } from "../components/Badges";

export default function InventoryPage() {
  const [summary, setSummary] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [purchaseOrders, setPurchaseOrders] = useState([]);
  const [products, setProducts] = useState([]);
  const [txType, setTxType] = useState("");
  const [tab, setTab] = useState("movements");

  const [stockForm, setStockForm] = useState({ product_id: "", type: "in", quantity: "10", notes: "" });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadAll = () => {
    inventoryAPI.overview().then((r) => setSummary(r.data.summary));
    inventoryAPI.transactions({ type: txType || undefined, per_page: 25 }).then((r) => setTransactions(r.data.transactions || []));
    inventoryAPI.purchaseOrders().then((r) => setPurchaseOrders(r.data.purchase_orders || []));
    productsAPI.list({ per_page: 100 }).then((r) => setProducts(r.data.products || []));
  };

  useEffect(() => {
    loadAll();
  }, [txType]);

  const handleStockAdjust = async (e) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const payload = {
        product_id: Number(stockForm.product_id),
        quantity: Number(stockForm.quantity),
        notes: stockForm.notes,
      };
      if (stockForm.type === "in") {
        await inventoryAPI.stockIn(payload);
        setMsg("Stock-in recorded successfully.");
      } else {
        await inventoryAPI.stockOut(payload);
        setMsg("Stock-out recorded successfully.");
      }
      setStockForm({ ...stockForm, notes: "" });
      loadAll();
    } catch (error) {
      setErr(getErrorMessage(error));
    }
  };

  const handleReceivePO = async (poId) => {
    await inventoryAPI.receivePurchaseOrder(poId);
    loadAll();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Inventory &amp; Stock Ledger</h1>
        <p className="text-sm text-slate-500">Atomic stock-in, stock-out, purchase orders, and full movement history.</p>
      </div>

      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Total Units</p>
            <p className="mt-2 text-2xl font-bold text-slate-900">{formatNumber(summary.total_units)}</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Cost Valuation</p>
            <p className="mt-2 text-2xl font-bold text-emerald-600">{formatCurrency(summary.total_cost_value)}</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Retail Valuation</p>
            <p className="mt-2 text-2xl font-bold text-blue-600">{formatCurrency(summary.total_retail_value)}</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Low / Out of Stock</p>
            <p className="mt-2 text-2xl font-bold text-amber-600">{summary.low_stock_count} / {summary.out_of_stock_count}</p>
          </div>
        </div>
      )}

      {/* Quick Stock-In / Stock-Out Form */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900 mb-4">Record Stock Movement</h2>
        {msg && <div className="mb-3 p-3 rounded-xl bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
        {err && <div className="mb-3 p-3 rounded-xl bg-rose-50 text-rose-700 text-sm">{err}</div>}
        <form onSubmit={handleStockAdjust} className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-slate-600 mb-1">Product</label>
            <select
              required
              value={stockForm.product_id}
              onChange={(e) => setStockForm({ ...stockForm, product_id: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white"
            >
              <option value="">Select product...</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.name} (Stock: {p.current_stock})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Direction</label>
            <select
              value={stockForm.type}
              onChange={(e) => setStockForm({ ...stockForm, type: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white"
            >
              <option value="in">Stock In (+)</option>
              <option value="out">Stock Out (-)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Quantity</label>
            <input
              type="number"
              min="1"
              required
              value={stockForm.quantity}
              onChange={(e) => setStockForm({ ...stockForm, quantity: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium flex items-center justify-center gap-1.5"
          >
            {stockForm.type === "in" ? <ArrowDownLeft className="w-4 h-4" /> : <ArrowUpRight className="w-4 h-4" />}
            Submit
          </button>
          <div className="md:col-span-5">
            <input
              type="text"
              value={stockForm.notes}
              onChange={(e) => setStockForm({ ...stockForm, notes: e.target.value })}
              placeholder="Optional reason or reference note..."
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
          </div>
        </form>
      </div>

      {/* Tabs */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="inline-flex rounded-xl bg-slate-200/70 p-1">
          <button
            onClick={() => setTab("movements")}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium ${tab === "movements" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"}`}
          >
            Movement Ledger
          </button>
          <button
            onClick={() => setTab("po")}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium ${tab === "po" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"}`}
          >
            Purchase Orders ({purchaseOrders.length})
          </button>
        </div>

        {tab === "movements" && (
          <select
            value={txType}
            onChange={(e) => setTxType(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
          >
            <option value="">All Movement Types</option>
            <option value="stock_in">Stock In</option>
            <option value="stock_out">Stock Out</option>
            <option value="sale">Sale</option>
            <option value="purchase">Purchase</option>
            <option value="adjustment">Adjustment</option>
          </select>
        )}
      </div>

      {tab === "movements" ? (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Change</th>
                  <th className="px-4 py-3">Stock (Before → After)</th>
                  <th className="px-4 py-3">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {transactions.map((t) => (
                  <tr key={t.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 text-xs text-slate-500">{formatDateTime(t.created_at)}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">{t.product_name} <span className="text-xs text-slate-400">({t.product_sku})</span></td>
                    <td className="px-4 py-3"><TransactionBadge type={t.transaction_type} /></td>
                    <td className={`px-4 py-3 font-bold ${t.quantity_change >= 0 ? "text-emerald-600" : "text-rose-600"}`}>
                      {t.quantity_change >= 0 ? `+${t.quantity_change}` : t.quantity_change}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{t.previous_stock} → <span className="font-semibold text-slate-900">{t.new_stock}</span></td>
                    <td className="px-4 py-3 text-slate-500 text-xs">{t.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                  <th className="px-4 py-3">PO #</th>
                  <th className="px-4 py-3">Supplier</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Total Cost</th>
                  <th className="px-4 py-3">Notes</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {purchaseOrders.map((po) => (
                  <tr key={po.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-mono font-semibold text-slate-800">{po.po_number}</td>
                    <td className="px-4 py-3 text-slate-700">{po.supplier_name || "—"}</td>
                    <td className="px-4 py-3 capitalize">{po.status}</td>
                    <td className="px-4 py-3 font-medium">{formatCurrency(po.total_cost)}</td>
                    <td className="px-4 py-3 text-xs text-slate-500">{po.notes}</td>
                    <td className="px-4 py-3 text-right">
                      {po.status !== "received" && (
                        <button
                          onClick={() => handleReceivePO(po.id)}
                          className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-emerald-50 text-emerald-700 text-xs font-semibold hover:bg-emerald-100"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          Mark Received
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
