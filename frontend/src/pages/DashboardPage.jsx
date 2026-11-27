import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Package,
  DollarSign,
  Boxes,
  AlertTriangle,
  XCircle,
  ShoppingBag,
  TrendingUp,
  RefreshCw,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { dashboardAPI } from "../services/api";
import { formatCurrency, formatNumber, formatDateTime } from "../utils/formatters";
import { SeverityBadge, TransactionBadge } from "../components/Badges";

const PIE_COLORS = ["#10b981", "#2563eb", "#6366f1", "#f59e0b", "#ec4899", "#06b6d4"];

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadStats = () => {
    setLoading(true);
    dashboardAPI
      .stats()
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadStats();
  }, []);

  if (loading || !data) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-56 bg-slate-200 rounded-lg animate-pulse" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="h-28 bg-white rounded-2xl border border-slate-200 animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  const s = data.summary;
  const kpis = [
    { label: "Total Products", value: formatNumber(s.total_products), icon: Package, color: "text-blue-600 bg-blue-50" },
    { label: "Inventory Value", value: formatCurrency(s.total_inventory_value), icon: DollarSign, color: "text-emerald-600 bg-emerald-50" },
    { label: "Units in Stock", value: formatNumber(s.total_units_in_stock), icon: Boxes, color: "text-indigo-600 bg-indigo-50" },
    { label: "Low-Stock Products", value: formatNumber(s.low_stock_count), icon: AlertTriangle, color: "text-amber-600 bg-amber-50" },
    { label: "Out-of-Stock", value: formatNumber(s.out_of_stock_count), icon: XCircle, color: "text-rose-600 bg-rose-50" },
    { label: "Total Sales", value: formatNumber(s.total_sales), icon: ShoppingBag, color: "text-blue-600 bg-blue-50" },
    { label: "Estimated Revenue", value: formatCurrency(s.estimated_revenue), icon: TrendingUp, color: "text-emerald-600 bg-emerald-50" },
    { label: "Reorder Required", value: formatNumber(s.reorder_required_count), icon: RefreshCw, color: "text-amber-600 bg-amber-50" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Inventory &amp; Demand Dashboard</h1>
          <p className="text-sm text-slate-500">Real-time metrics calculated from your database records.</p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/sales"
            className="px-4 py-2 rounded-xl bg-white border border-slate-200 text-sm font-medium text-slate-700 hover:bg-slate-50 transition"
          >
            Record Sale
          </Link>
          <Link
            to="/forecasting"
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-blue-600 text-white text-sm font-medium hover:opacity-95 transition"
          >
            Run ML Forecast
          </Link>
        </div>
      </div>

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <div
              key={k.label}
              className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">{k.label}</span>
                <div className={`p-2 rounded-xl ${k.color}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <p className="mt-3 text-2xl font-bold text-slate-900">{k.value}</p>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Monthly Sales &amp; Profit</h2>
          <p className="text-xs text-slate-500 mb-4">Aggregated completed sales revenue over time</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.monthly_sales}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2563eb" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#2563eb" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="profGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 12 }} stroke="#64748b" />
                <Tooltip formatter={(val) => formatCurrency(val)} />
                <Area type="monotone" dataKey="revenue" name="Revenue" stroke="#2563eb" fill="url(#revGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="profit" name="Profit" stroke="#10b981" fill="url(#profGrad)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Inventory Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Units in stock by category</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.inventory_distribution}
                  dataKey="units"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={3}
                >
                  {data.inventory_distribution.map((_, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1.5 mt-2">
            {data.inventory_distribution.map((c, idx) => (
              <div key={c.name} className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-2 text-slate-600">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }} />
                  {c.name}
                </span>
                <span className="font-semibold text-slate-800">{formatNumber(c.units)} units</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Bottom Grid: Top Selling, Alerts, Forecast Overview, Recent Transactions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Top-Selling Products</h2>
            <Link to="/analytics" className="text-xs font-medium text-blue-600 hover:underline">View analytics</Link>
          </div>
          <div className="space-y-3">
            {data.top_selling_products.length === 0 ? (
              <p className="text-sm text-slate-500">No sales recorded yet.</p>
            ) : (
              data.top_selling_products.map((p) => (
                <div key={p.id} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{p.name}</p>
                    <p className="text-xs text-slate-500">{p.sku} • {p.current_stock} in stock</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-slate-900">{p.units_sold} sold</p>
                    <p className="text-xs text-emerald-600 font-medium">{formatCurrency(p.revenue)}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Active Stock Alerts</h2>
            <Link to="/alerts" className="text-xs font-medium text-blue-600 hover:underline">Manage alerts</Link>
          </div>
          <div className="space-y-3">
            {data.low_stock_alerts.length === 0 ? (
              <p className="text-sm text-slate-500">All inventory levels are healthy.</p>
            ) : (
              data.low_stock_alerts.map((a) => (
                <div key={a.id} className="flex items-start justify-between gap-3 py-2 border-b border-slate-100 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{a.title}</p>
                    <p className="text-xs text-slate-500">{a.message}</p>
                  </div>
                  <SeverityBadge severity={a.severity} />
                </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Demand Forecasting Overview</h2>
            <Link to="/forecasting" className="text-xs font-medium text-blue-600 hover:underline">Open forecaster</Link>
          </div>
          <div className="space-y-3">
            {data.forecast_overview.length === 0 ? (
              <p className="text-sm text-slate-500">No forecasts generated yet.</p>
            ) : (
              data.forecast_overview.map((f) => (
                <div key={f.product_id} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{f.product_name}</p>
                    <p className="text-xs text-slate-500">
                      Stock: {f.current_stock} • 7d: {f.predicted_7d_demand} • 30d: {f.predicted_30d_demand}
                    </p>
                  </div>
                  {f.recommended_reorder_qty > 0 ? (
                    <span className="px-2.5 py-1 rounded-lg bg-amber-50 text-amber-700 text-xs font-semibold">
                      Reorder +{f.recommended_reorder_qty}
                    </span>
                  ) : (
                    <span className="px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 text-xs font-semibold">
                      Covered
                    </span>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Recent Inventory Transactions</h2>
            <Link to="/inventory" className="text-xs font-medium text-blue-600 hover:underline">Full ledger</Link>
          </div>
          <div className="space-y-3">
            {data.recent_transactions.length === 0 ? (
              <p className="text-sm text-slate-500">No transactions yet.</p>
            ) : (
              data.recent_transactions.map((t) => (
                <div key={t.id} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{t.product_name}</p>
                    <p className="text-xs text-slate-500">{formatDateTime(t.created_at)}</p>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <span className={`text-sm font-semibold ${t.quantity_change >= 0 ? "text-emerald-600" : "text-rose-600"}`}>
                      {t.quantity_change >= 0 ? `+${t.quantity_change}` : t.quantity_change}
                    </span>
                    <TransactionBadge type={t.transaction_type} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
