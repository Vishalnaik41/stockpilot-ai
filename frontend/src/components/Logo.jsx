import { Boxes } from "lucide-react";

export default function Logo({ light = false }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-emerald-500 to-blue-600 flex items-center justify-center shadow-sm">
        <Boxes className="w-5 h-5 text-white" />
      </div>
      <div className="leading-tight">
        <span className={`font-bold text-lg tracking-tight ${light ? "text-white" : "text-slate-900"}`}>
          StockPilot
        </span>
        <span className="ml-1 text-xs font-semibold px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-500">
          AI
        </span>
      </div>
    </div>
  );
}
