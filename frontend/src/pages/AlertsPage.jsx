import { useEffect, useState } from "react";
import { RefreshCw, CheckCircle } from "lucide-react";
import { alertsAPI } from "../services/api";
import { SeverityBadge } from "../components/Badges";
import { formatDateTime } from "../utils/formatters";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [typeFilter, setTypeFilter] = useState("");
  const [includeResolved, setIncludeResolved] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadAlerts = (refresh = false) => {
    setLoading(true);
    alertsAPI
      .list({
        alert_type: typeFilter || undefined,
        include_resolved: includeResolved,
        refresh,
      })
      .then((res) => setAlerts(res.data.alerts || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAlerts(false);
  }, [typeFilter, includeResolved]);

  const handleResolve = async (id) => {
    await alertsAPI.resolve(id);
    loadAlerts(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Smart Stock Alerts &amp; Reorder Engine</h1>
          <p className="text-sm text-slate-500">
            Automated alerts computed from stock thresholds, supplier lead times, and predicted demand.
          </p>
        </div>
        <button
          onClick={() => loadAlerts(true)}
          className="px-4 py-2 rounded-xl bg-white border border-slate-200 text-sm font-medium text-slate-700 hover:bg-slate-50 flex items-center gap-2 self-start"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
          Recalculate Alerts
        </button>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {[
            { val: "", label: "All Types" },
            { val: "out_of_stock", label: "Out of Stock" },
            { val: "low_stock", label: "Low Stock" },
            { val: "fast_moving", label: "Fast Moving" },
            { val: "overstock", label: "Overstock" },
            { val: "slow_moving", label: "Slow Moving" },
          ].map((t) => (
            <button
              key={t.val}
              onClick={() => setTypeFilter(t.val)}
              className={`px-3 py-1.5 rounded-xl text-xs font-medium transition ${
                typeFilter === t.val ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-2 text-sm text-slate-600 cursor-pointer">
          <input
            type="checkbox"
            checked={includeResolved}
            onChange={(e) => setIncludeResolved(e.target.checked)}
            className="rounded border-slate-300"
          />
          Show resolved alerts
        </label>
      </div>

      <div className="space-y-3">
        {alerts.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500">
            No alerts matching your filter.
          </div>
        ) : (
          alerts.map((a) => (
            <div key={a.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="space-y-1.5">
                <div className="flex items-center gap-2.5 flex-wrap">
                  <SeverityBadge severity={a.severity} />
                  <h3 className="font-semibold text-slate-900">{a.title}</h3>
                  <span className="text-xs font-mono text-slate-400">{a.product_sku}</span>
                </div>
                <p className="text-sm text-slate-700">{a.message}</p>
                <p className="text-xs text-slate-500 bg-slate-50 px-3 py-2 rounded-xl border border-slate-100">
                  <strong>Why:</strong> {a.reason}
                </p>
                <p className="text-xs text-slate-400">Detected {formatDateTime(a.created_at)}</p>
              </div>

              <div className="flex items-center gap-3 shrink-0">
                {a.recommended_reorder_qty > 0 && (
                  <div className="px-3.5 py-2 rounded-xl bg-amber-50 border border-amber-200 text-center">
                    <p className="text-[11px] uppercase font-semibold text-amber-700">Reorder Qty</p>
                    <p className="text-lg font-bold text-amber-800">+{a.recommended_reorder_qty}</p>
                  </div>
                )}
                {!a.is_resolved ? (
                  <button
                    onClick={() => handleResolve(a.id)}
                    className="px-3.5 py-2 rounded-xl bg-emerald-50 text-emerald-700 hover:bg-emerald-100 text-xs font-semibold flex items-center gap-1.5"
                  >
                    <CheckCircle className="w-4 h-4" />
                    Resolve
                  </button>
                ) : (
                  <span className="px-3 py-1.5 rounded-xl bg-slate-100 text-slate-500 text-xs font-medium">Resolved</span>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
