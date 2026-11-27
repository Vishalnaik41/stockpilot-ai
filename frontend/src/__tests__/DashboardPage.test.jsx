import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import DashboardPage from "../pages/DashboardPage";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    user: { business_name: "Demo Corp", email: "demo@stockpilot.ai" },
    isAuthenticated: true,
  }),
}));

// Use vi.hoisted to define data before vi.mock is hoisted
const { mockStatsData } = vi.hoisted(() => ({
  mockStatsData: {
    summary: {
      total_products: 26,
      total_inventory_value: 45000,
      total_units_in_stock: 1850,
      low_stock_count: 4,
      out_of_stock_count: 1,
      total_sales: 135,
      total_revenue: 28500,
      products_needing_reorder: 5,
    },
    monthly_sales: [
      { month: "2026-09", revenue: 8000, profit: 2000 },
      { month: "2026-10", revenue: 10000, profit: 2500 },
    ],
    inventory_distribution: [
      { category: "Electronics", value: 20000, count: 8 },
    ],
    top_selling_products: [
      { product_id: 1, product_name: "Laptop Pro X", total_quantity: 45, total_revenue: 67500 },
    ],
    low_stock_alerts: [],
    recent_transactions: [],
    forecast_overview: [],
  },
}));

vi.mock("../services/api", () => ({
  dashboardAPI: {
    stats: vi.fn().mockResolvedValue({ data: mockStatsData }),
  },
  default: { defaults: { headers: { common: {} } } },
}));

function renderDashboard() {
  return render(
    <MemoryRouter>
      <DashboardPage />
    </MemoryRouter>
  );
}

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders without crashing", () => {
    renderDashboard();
    expect(document.body).toBeTruthy();
  });

  it("renders all KPI card titles after data loads", async () => {
    renderDashboard();
    await waitFor(() => {
      expect(screen.getByText(/total products/i)).toBeInTheDocument();
    }, { timeout: 3000 });
    expect(screen.getByText(/inventory value/i)).toBeInTheDocument();
    // "Units in Stock" appears in both a KPI card and a chart subtitle — use getAllByText
    expect(screen.getAllByText(/units in stock/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/low.?stock/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/out.?of.?stock/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/total sales/i)).toBeInTheDocument();
    expect(screen.getAllByText(/revenue/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/reorder/i).length).toBeGreaterThanOrEqual(1);
  });

  it("renders KPI values from API data", async () => {
    renderDashboard();
    await waitFor(() => {
      expect(screen.getByText("26")).toBeInTheDocument();
    }, { timeout: 3000 });
    expect(screen.getByText("135")).toBeInTheDocument();
  });
});
