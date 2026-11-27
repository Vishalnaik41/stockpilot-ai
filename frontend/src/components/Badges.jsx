export function StockStatusBadge({ status }) {
  const map = {
    in_stock: "bg-emerald-50 text-emerald-700 border-emerald-200",
    low_stock: "bg-amber-50 text-amber-700 border-amber-200",
    out_of_stock: "bg-rose-50 text-rose-700 border-rose-200",
    overstock: "bg-blue-50 text-blue-700 border-blue-200",
  };
  const labels = {
    in_stock: "In Stock",
    low_stock: "Low Stock",
    out_of_stock: "Out of Stock",
    overstock: "Overstock",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${map[status] || map.in_stock}`}>
      {labels[status] || status}
    </span>
  );
}

export function SeverityBadge({ severity }) {
  const map = {
    critical: "bg-rose-50 text-rose-700 border-rose-200",
    warning: "bg-amber-50 text-amber-700 border-amber-200",
    info: "bg-blue-50 text-blue-700 border-blue-200",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize ${map[severity] || map.info}`}>
      {severity}
    </span>
  );
}

export function TransactionBadge({ type }) {
  const map = {
    stock_in: "bg-emerald-50 text-emerald-700 border-emerald-200",
    purchase: "bg-blue-50 text-blue-700 border-blue-200",
    sale: "bg-indigo-50 text-indigo-700 border-indigo-200",
    stock_out: "bg-rose-50 text-rose-700 border-rose-200",
    adjustment: "bg-slate-100 text-slate-700 border-slate-200",
  };
  const labels = {
    stock_in: "Stock In",
    purchase: "Purchase",
    sale: "Sale",
    stock_out: "Stock Out",
    adjustment: "Adjustment",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${map[type] || map.adjustment}`}>
      {labels[type] || type}
    </span>
  );
}
