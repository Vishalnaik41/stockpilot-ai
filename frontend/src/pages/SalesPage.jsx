import { useEffect, useState } from "react";
import { Plus, Download, Trash2, Eye, X } from "lucide-react";
import { salesAPI, productsAPI } from "../services/api";
import { formatCurrency, formatDateTime, getErrorMessage, downloadCsvBlob } from "../utils/formatters";

export default function SalesPage() {
  const [sales, setSales] = useState([]);
  const [products, setProducts] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, pages: 1, total: 0 });
  const [page, setPage] = useState(1);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const [customerName, setCustomerName] = useState("Walk-in Customer");
  const [items, setItems] = useState([{ product_id: "", quantity: 1 }]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [selectedSale, setSelectedSale] = useState(null);

  const loadSales = () => {
    salesAPI
      .list({
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        page,
        per_page: 12,
      })
      .then((res) => {
        setSales(res.data.sales || []);
        setPagination(res.data.pagination || { page: 1, pages: 1, total: 0 });
      });
  };

  const loadProducts = () => {
    productsAPI.list({ per_page: 100 }).then((res) => setProducts(res.data.products || []));
  };

  useEffect(() => {
    loadProducts();
  }, []);

  useEffect(() => {
    loadSales();
  }, [page, startDate, endDate]);

  const productMap = Object.fromEntries(products.map((p) => [String(p.id), p]));

  const calcTotals = () => {
    let rev = 0;
    let cost = 0;
    for (const row of items) {
      const p = productMap[String(row.product_id)];
      if (p && row.quantity > 0) {
        rev += p.selling_price * Number(row.quantity);
        cost += p.purchase_price * Number(row.quantity);
      }
    }
    return { rev, profit: rev - cost };
  };

  const handleAddRow = () => setItems([...items, { product_id: "", quantity: 1 }]);
  const handleRemoveRow = (idx) => setItems(items.filter((_, i) => i !== idx));

  const handleSubmitSale = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    const validItems = items
      .filter((r) => r.product_id && Number(r.quantity) > 0)
      .map((r) => ({ product_id: Number(r.product_id), quantity: Number(r.quantity) }));

    if (validItems.length === 0) {
      setError("Please select at least one product and valid quantity.");
      return;
    }

    try {
      const res = await salesAPI.create({
        customer_name: customerName,
        items: validItems,
      });
      setSuccess(`Sale ${res.data.sale.sale_number} recorded! Inventory updated.`);
      setItems([{ product_id: "", quantity: 1 }]);
      loadProducts();
      loadSales();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleExport = async () => {
    const res = await salesAPI.exportCsv();
    downloadCsvBlob(res.data, "stockpilot_sales.csv");
  };

  const { rev, profit } = calcTotals();

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Sales &amp; Order History</h1>
          <p className="text-sm text-slate-500">Recording a sale automatically deducts stock and logs inventory movement.</p>
        </div>
        <button
          onClick={handleExport}
          className="px-4 py-2 rounded-xl bg-white border border-slate-200 text-sm font-medium text-slate-700 hover:bg-slate-50 flex items-center gap-2 self-start"
        >
          <Download className="w-4 h-4" />
          Export Sales CSV
        </button>
      </div>

      {/* New Sale Form */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900 mb-4">Record New Sale</h2>
        {error && <div className="mb-3 p-3 rounded-xl bg-rose-50 text-rose-700 text-sm">{error}</div>}
        {success && <div className="mb-3 p-3 rounded-xl bg-emerald-50 text-emerald-700 text-sm">{success}</div>}

        <form onSubmit={handleSubmitSale} className="space-y-4">
          <div className="max-w-sm">
            <label className="block text-xs font-medium text-slate-600 mb-1">Customer Name</label>
            <input
              type="text"
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>

          <div className="space-y-2">
            {items.map((row, idx) => {
              const p = productMap[String(row.product_id)];
              return (
                <div key={idx} className="flex flex-wrap sm:flex-nowrap items-center gap-3">
                  <select
                    required
                    value={row.product_id}
                    onChange={(e) => {
                      const next = [...items];
                      next[idx].product_id = e.target.value;
                      setItems(next);
                    }}
                    className="flex-1 min-w-[200px] px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white"
                  >
                    <option value="">Select product...</option>
                    {products.map((prod) => (
                      <option key={prod.id} value={prod.id}>
                        {prod.name} — {formatCurrency(prod.selling_price)} (Stock: {prod.current_stock})
                      </option>
                    ))}
                  </select>
                  <input
                    type="number"
                    min="1"
                    max={p ? Math.max(1, p.current_stock) : 9999}
                    value={row.quantity}
                    onChange={(e) => {
                      const next = [...items];
                      next[idx].quantity = e.target.value;
                      setItems(next);
                    }}
                    className="w-24 px-3 py-2 rounded-xl border border-slate-300 text-sm"
                  />
                  <span className="text-sm font-medium text-slate-700 w-24 text-right">
                    {p ? formatCurrency(p.selling_price * Number(row.quantity || 0)) : "$0.00"}
                  </span>
                  {items.length > 1 && (
                    <button type="button" onClick={() => handleRemoveRow(idx)} className="p-2 text-rose-500 hover:bg-rose-50 rounded-lg">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 pt-2 border-t border-slate-100">
            <button type="button" onClick={handleAddRow} className="text-sm font-medium text-blue-600 hover:text-blue-700 flex items-center gap-1">
              <Plus className="w-4 h-4" /> Add another item
            </button>
            <div className="flex items-center gap-6">
              <div className="text-right">
                <p className="text-xs text-slate-500">Total Revenue / Est. Profit</p>
                <p className="text-lg font-bold text-slate-900">
                  {formatCurrency(rev)} <span className="text-sm text-emerald-600 font-semibold">(+{formatCurrency(profit)})</span>
                </p>
              </div>
              <button
                type="submit"
                className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-blue-600 text-white text-sm font-semibold hover:opacity-95"
              >
                Complete Sale
              </button>
            </div>
          </div>
        </form>
      </div>

      {/* Date Filter & Table */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap items-center gap-3">
        <span className="text-sm font-medium text-slate-600">Filter by date:</span>
        <input type="date" value={startDate} onChange={(e) => { setStartDate(e.target.value); setPage(1); }} className="px-3 py-1.5 rounded-xl border border-slate-200 text-sm" />
        <span className="text-slate-400">to</span>
        <input type="date" value={endDate} onChange={(e) => { setEndDate(e.target.value); setPage(1); }} className="px-3 py-1.5 rounded-xl border border-slate-200 text-sm" />
        {(startDate || endDate) && (
          <button onClick={() => { setStartDate(""); setEndDate(""); }} className="text-xs text-blue-600 hover:underline">Clear</button>
        )}
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                <th className="px-4 py-3">Sale #</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Units</th>
                <th className="px-4 py-3">Total</th>
                <th className="px-4 py-3">Profit</th>
                <th className="px-4 py-3 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {sales.map((s) => (
                <tr key={s.id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-3 font-mono font-semibold text-slate-800">{s.sale_number}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">{formatDateTime(s.sale_date)}</td>
                  <td className="px-4 py-3 text-slate-800">{s.customer_name}</td>
                  <td className="px-4 py-3 text-slate-600">{s.item_count}</td>
                  <td className="px-4 py-3 font-semibold text-slate-900">{formatCurrency(s.total_amount)}</td>
                  <td className="px-4 py-3 font-medium text-emerald-600">{formatCurrency(s.profit)}</td>
                  <td className="px-4 py-3 text-right">
                    <button onClick={() => setSelectedSale(s)} className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100">
                      <Eye className="w-4 h-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {pagination.pages > 1 && (
          <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-sm">
            <span className="text-slate-500">Page {pagination.page} of {pagination.pages} ({pagination.total} sales)</span>
            <div className="flex gap-2">
              <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="px-3 py-1 rounded-lg border border-slate-200 disabled:opacity-40">Previous</button>
              <button disabled={page >= pagination.pages} onClick={() => setPage((p) => p + 1)} className="px-3 py-1 rounded-lg border border-slate-200 disabled:opacity-40">Next</button>
            </div>
          </div>
        )}
      </div>

      {selectedSale && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-slate-900">Sale {selectedSale.sale_number}</h3>
              <button onClick={() => setSelectedSale(null)} className="text-slate-400 hover:text-slate-600"><X className="w-5 h-5" /></button>
            </div>
            <p className="text-sm text-slate-600 mb-4">Customer: <strong>{selectedSale.customer_name}</strong></p>
            <div className="space-y-2 mb-4">
              {selectedSale.items?.map((i) => (
                <div key={i.id} className="flex items-center justify-between text-sm p-2.5 rounded-xl bg-slate-50">
                  <div>
                    <p className="font-medium text-slate-900">{i.product_name}</p>
                    <p className="text-xs text-slate-500">{i.quantity} × {formatCurrency(i.unit_price)}</p>
                  </div>
                  <span className="font-semibold text-slate-900">{formatCurrency(i.subtotal)}</span>
                </div>
              ))}
            </div>
            <div className="flex justify-between pt-3 border-t border-slate-200 text-sm font-bold">
              <span>Total: {formatCurrency(selectedSale.total_amount)}</span>
              <span className="text-emerald-600">Profit: {formatCurrency(selectedSale.profit)}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
