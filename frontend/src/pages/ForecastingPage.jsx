import { useEffect, useState } from "react";
import { Sparkles, RefreshCw, AlertCircle, CheckCircle2 } from "lucide-react";
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { forecastAPI, productsAPI } from "../services/api";
import { formatDateTime } from "../utils/formatters";

export default function ForecastingPage() {
  const [products, setProducts] = useState([]);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [batchLoading, setBatchLoading] = useState(false);

  useEffect(() => {
    productsAPI.list({ per_page: 100 }).then((res) => {
      const list = res.data.products || [];
      setProducts(list);
      if (list.length > 0) {
        setSelectedProductId(String(list[0].id));
      }
    });
  }, []);

  useEffect(() => {
    if (!selectedProductId) return;
    setLoading(true);
    forecastAPI
      .getByProduct(selectedProductId)
      .then((res) => setForecast(res.data.forecast))
      .finally(() => setLoading(false));
  }, [selectedProductId]);

  const handleRegenerate = async () => {
    if (!selectedProductId) return;
    setLoading(true);
    try {
      const res = await forecastAPI.generate({ product_id: Number(selectedProductId), horizon_days: 30 });
      setForecast(res.data.forecast);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateAll = async () => {
    setBatchLoading(true);
    try {
      await forecastAPI.generate({ all_products: true, horizon_days: 30 });
      if (selectedProductId) {
        const res = await forecastAPI.getByProduct(selectedProductId);
        setForecast(res.data.forecast);
      }
    } finally {
      setBatchLoading(false);
    }
  };

  const chartData = forecast
    ? [
        ...(forecast.historical_series || []).slice(-30).map((h) => ({
          date: h.date.slice(5),
          actual: h.actual,
        })),
        ...(forecast.daily_predictions || []).map((p) => ({
          date: p.date.slice(5),
          predicted: p.predicted,
          baseline: p.baseline,
        })),
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">ML Demand Forecasting</h1>
          <p className="text-sm text-slate-500">
            Random Forest regression vs 7-Day Moving Average baseline with chronological holdout evaluation.
          </p>
        </div>
        <button
          onClick={handleGenerateAll}
          disabled={batchLoading}
          className="px-4 py-2 rounded-xl bg-white border border-slate-200 text-sm font-medium text-slate-700 hover:bg-slate-50 flex items-center gap-2 self-start disabled:opacity-50"
        >
          <Sparkles className="w-4 h-4 text-emerald-600" />
          {batchLoading ? "Training all SKUs..." : "Forecast All Products"}
        </button>
      </div>

      {/* Product Selector */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 flex-1 min-w-[260px]">
          <label className="text-sm font-medium text-slate-700 shrink-0">Select Product:</label>
          <select
            value={selectedProductId}
            onChange={(e) => setSelectedProductId(e.target.value)}
            className="flex-1 max-w-md px-3.5 py-2 rounded-xl border border-slate-300 text-sm bg-white"
          >
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.sku}) — Stock: {p.current_stock}
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={handleRegenerate}
          disabled={loading || !selectedProductId}
          className="px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-blue-600 text-white text-sm font-medium flex items-center gap-2 disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
          {loading ? "Evaluating..." : "Regenerate Forecast"}
        </button>
      </div>

      {forecast && (
        <>
          {/* Honest Data Sufficiency Banner */}
          <div
            className={`p-4 rounded-2xl border flex items-start gap-3 ${
              forecast.data_sufficient
                ? "bg-emerald-50/70 border-emerald-200 text-emerald-900"
                : "bg-amber-50 border-amber-200 text-amber-900"
            }`}
          >
            {forecast.data_sufficient ? (
              <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
            ) : (
              <AlertCircle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
            )}
            <div className="text-sm">
              <p className="font-semibold">
                Model: {forecast.model_type === "random_forest" ? "Random Forest Regressor" : "7-Day Moving Average Baseline"}
                {" • "}Generated {formatDateTime(forecast.generated_at)}
              </p>
              <p className="mt-0.5 opacity-90">{forecast.explanation}</p>
            </div>
          </div>

          {/* Forecast KPIs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-5">
              <p className="text-xs font-medium text-slate-500 uppercase">Next 7 Days Demand</p>
              <p className="mt-2 text-2xl font-bold text-blue-600">{forecast.predicted_7d_demand} units</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 p-5">
              <p className="text-xs font-medium text-slate-500 uppercase">Next 30 Days Demand</p>
              <p className="mt-2 text-2xl font-bold text-emerald-600">{forecast.predicted_30d_demand} units</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 p-5">
              <p className="text-xs font-medium text-slate-500 uppercase">Current Stock / Min</p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {forecast.current_stock} <span className="text-sm font-normal text-slate-400">/ {forecast.min_stock_threshold}</span>
              </p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 p-5">
              <p className="text-xs font-medium text-slate-500 uppercase">Recommended Reorder</p>
              <p className={`mt-2 text-2xl font-bold ${forecast.recommended_reorder_qty > 0 ? "text-amber-600" : "text-emerald-600"}`}>
                {forecast.recommended_reorder_qty > 0 ? `+${forecast.recommended_reorder_qty} units` : "Sufficient"}
              </p>
            </div>
          </div>

          {/* Chart */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900">Historical Sales &amp; 30-Day Demand Forecast</h2>
            <p className="text-xs text-slate-500 mb-4">Last 30 days actual sales + next 30 days predicted demand vs moving average baseline</p>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#64748b" />
                  <YAxis tick={{ fontSize: 12 }} stroke="#64748b" />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="actual" name="Historical Sales" stroke="#0f172a" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="predicted" name="ML Forecast" stroke="#10b981" strokeWidth={2.5} dot={false} />
                  <Line type="monotone" dataKey="baseline" name="Baseline (7d MA)" stroke="#94a3b8" strokeDasharray="5 5" strokeWidth={2} dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Evaluation Metrics Comparison */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900 mb-4">Chronological Holdout Evaluation Metrics</h2>
            <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
              <div className="p-4 rounded-xl bg-slate-50">
                <p className="text-xs text-slate-500">Training History</p>
                <p className="text-xl font-bold text-slate-900 mt-1">{forecast.training_days} days</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-50">
                <p className="text-xs text-slate-500">Model MAE</p>
                <p className="text-xl font-bold text-blue-600 mt-1">{forecast.mae ?? "N/A"}</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-50">
                <p className="text-xs text-slate-500">Model RMSE</p>
                <p className="text-xl font-bold text-blue-600 mt-1">{forecast.rmse ?? "N/A"}</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-50">
                <p className="text-xs text-slate-500">Baseline MAE (7d MA)</p>
                <p className="text-xl font-bold text-slate-700 mt-1">{forecast.baseline_mae ?? "N/A"}</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-50">
                <p className="text-xs text-slate-500">Baseline RMSE (7d MA)</p>
                <p className="text-xl font-bold text-slate-700 mt-1">{forecast.baseline_rmse ?? "N/A"}</p>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
