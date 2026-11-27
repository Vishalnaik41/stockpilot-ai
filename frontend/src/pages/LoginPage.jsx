import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, ShieldCheck, TrendingUp, PackageCheck } from "lucide-react";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../utils/formatters";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!email.trim() || !password) {
      setError("Please enter both email and password.");
      return;
    }
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate("/dashboard");
    } catch (err) {
      setError(getErrorMessage(err, "Invalid credentials"));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = () => {
    setEmail("demo@stockpilot.ai");
    setPassword("StockPilot!2026");
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-slate-50">
      <div className="hidden lg:flex flex-col justify-between bg-slate-900 text-white p-12">
        <Logo light />
        <div className="max-w-md space-y-6">
          <h1 className="text-4xl font-bold leading-tight">
            Intelligent inventory &amp; ML demand forecasting for modern teams.
          </h1>
          <p className="text-slate-400 text-base">
            Prevent stockouts, eliminate overstocking, and automate reorder planning with Random Forest demand prediction.
          </p>
          <div className="space-y-4 pt-4">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-emerald-500/15 text-emerald-400">
                <TrendingUp className="w-5 h-5" />
              </div>
              <div>
                <p className="font-semibold text-sm">ML Demand Forecasting</p>
                <p className="text-xs text-slate-400">Chronologically evaluated Random Forest vs Moving Average baseline.</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-blue-500/15 text-blue-400">
                <PackageCheck className="w-5 h-5" />
              </div>
              <div>
                <p className="font-semibold text-sm">Atomic Stock &amp; Sales Tracking</p>
                <p className="text-xs text-slate-400">Real-time ledger with automatic reorder alerts and CSV workflows.</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-indigo-500/15 text-indigo-400">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <div>
                <p className="font-semibold text-sm">Isolated Business Workspaces</p>
                <p className="text-xs text-slate-400">JWT-secured multi-tenant isolation for your inventory &amp; sales.</p>
              </div>
            </div>
          </div>
        </div>
        <p className="text-xs text-slate-500">© 2026 StockPilot AI. Built for modern operations.</p>
      </div>

      <div className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md bg-white rounded-2xl shadow-sm border border-slate-200 p-8">
          <div className="lg:hidden mb-6">
            <Logo />
          </div>
          <h2 className="text-2xl font-bold text-slate-900">Sign in to StockPilot AI</h2>
          <p className="text-sm text-slate-500 mt-1">Enter your workspace credentials to continue.</p>

          {error && (
            <div className="mt-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Email address</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-xl bg-gradient-to-r from-emerald-600 to-blue-600 hover:from-emerald-700 hover:to-blue-700 text-white font-semibold text-sm flex items-center justify-center gap-2 transition disabled:opacity-60"
            >
              {submitting ? "Signing in..." : "Sign In"}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="mt-5 p-3.5 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
            <div className="text-xs text-slate-600">
              <p className="font-semibold text-slate-800">Demo Account (Synthetic Data)</p>
              <p>demo@stockpilot.ai / StockPilot!2026</p>
            </div>
            <button
              type="button"
              onClick={fillDemo}
              className="px-3 py-1.5 rounded-lg bg-white border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-100 transition shrink-0"
            >
              Fill Demo
            </button>
          </div>

          <p className="mt-6 text-center text-sm text-slate-600">
            New business?{" "}
            <Link to="/register" className="font-semibold text-blue-600 hover:text-blue-700">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
