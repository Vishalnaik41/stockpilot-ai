import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { analyticsAPI, productsAPI, salesAPI } from "../services/api";
import { formatCurrency, formatNumber, downloadCsvBlob } from "../utils/formatters";

export default function AnalyticsPage() {
  const [days, setDays] = useState(30);
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
  const [overview, setOverview] = useState(null);
  const [salesTrend, setSalesTrend] = useState([]);
  const [productPerf, setProductPerf] = useState({ best_selling: [], slow_moving: [] });

  useEffect(() => {
    const params = customStart && customEnd ? { start_date: customStart, end_date: customEnd } : { days };
    analyticsAPI.overview(params).then((r) => setOverview(r.data));
    analyticsAPI.sales(params).then((r) => setSalesTrend(r.data.daily_sales || []));
    analyticsAPI.products(params).then((r) => setProductPerf(r.data));
  }, [days, customStart, customEnd]);

  const exportSales = async () => {
    const res = await salesAPI.exportCsv();
    downloadCsvBlob(res.data, "stockpilot_sales_report.csv");
  };

  const exportInventory = async () => {
    const res = await productsAPI.exportCsv();
    downloadCsvBlob(res.data, "stockpilot_inventory_report.csv");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Analytics &amp; Reports</h1>
          <p className="text-sm text-slate-500">Revenue, stock movement, category performance, and product velocity.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={exportSales} className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Sales CSV
          </button>
          <button onClick={exportInventory} className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Inventory CSV
          </button>
        </div>
      </div>

      {/* Date Filters */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          {[7, 30, 90].map((d) => (
            <button
              key={d}
              onClick={() => {
                setCustomStart("");
                setCustomEnd("");
                setDays(d);
              }}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold ${
                !customStart && days === d ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-600"
              }`}
            >
              Last {d} Days
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 text-sm">
          <input type="date" value={customStart} onChange={(e) => setCustomStart(e.target.value)} className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs" />
          <span className="text-slate-400">to</span>
          <input type="date" value={customEnd} onChange={(e) => setCustomEnd(e.target.value)} className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs" />
        </div>
      </div>

      {overview && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Total Revenue</p>
            <p className="mt-2 text-2xl font-bold text-slate-900">{formatCurrency(overview.overview.total_revenue)}</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Gross Profit</p>
            <p className="mt-2 text-2xl font-bold text-emerald-600">{formatCurrency(overview.overview.total_profit)}</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Total Sales / Units</p>
            <p className="mt-2 text-2xl font-bold text-blue-600">
              {formatNumber(overview.overview.total_sales)} <span className="text-sm font-normal text-slate-400">({formatNumber(overview.overview.total_units_sold)} units)</span>
            </p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <p className="text-xs font-medium text-slate-500 uppercase">Inventory Cost Value</p>
            <p className="mt-2 text-2xl font-bold text-slate-900">{formatCurrency(overview.overview.inventory_cost_valuation)}</p>
          </div>
        </div>
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Daily Revenue &amp; Profit Trend</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={salesTrend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip formatter={(val) => formatCurrency(val)} />
                <Legend />
                <Line type="monotone" dataKey="revenue" name="Revenue" stroke="#2563eb" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="profit" name="Profit" stroke="#10b981" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Category-wise Sales Revenue</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview?.category_sales || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip formatter={(val) => formatCurrency(val)} />
                <Bar dataKey="revenue" name="Revenue" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Best-selling vs Slow-moving */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Best-Selling Products</h2>
          <div className="space-y-2.5">
            {productPerf.best_selling.map((p) => (
              <div key={p.id} className="flex items-center justify-between text-sm py-2 border-b border-slate-100 last:border-0">
                <div>
                  <p className="font-medium text-slate-900">{p.name}</p>
                  <p className="text-xs text-slate-500">{p.category} • Stock: {p.current_stock}</p>
                </div>
                <div className="text-right">
                  <p className="font-semibold text-slate-900">{p.units_sold} units</p>
                  <p className="text-xs text-emerald-600">{formatCurrency(p.revenue)}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Slow-Moving Products</h2>
          <div className="space-y-2.5">
            {productPerf.slow_moving.map((p) => (
              <div key={p.id} className="flex items-center justify-between text-sm py-2 border-b border-slate-100 last:border-0">
                <div>
                  <p className="font-medium text-slate-900">{p.name}</p>
                  <p className="text-xs text-slate-500">{p.category} • Stock: {p.current_stock}</p>
                </div>
                <div className="text-right">
                  <p className="font-semibold text-amber-600">{p.units_sold} units sold</p>
                  <p className="text-xs text-slate-500">{p.current_stock} on hand</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
