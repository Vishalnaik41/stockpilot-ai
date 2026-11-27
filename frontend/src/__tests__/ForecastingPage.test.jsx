import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ForecastingPage from "../pages/ForecastingPage";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    user: { business_name: "Demo Corp" },
    isAuthenticated: true,
  }),
}));

const { mockProductsData, mockForecastData } = vi.hoisted(() => {
  const forecastEntry = {
    id: 1,
    product_id: 1,
    product_name: "Laptop Pro X",
    model_type: "random_forest",
    data_sufficient: true,
    mae: 1.2,
    rmse: 1.8,
    baseline_mae: 2.5,
    baseline_rmse: 3.1,
    forecast_horizon_days: 30,
    daily_predictions: Array.from({ length: 30 }, (_, i) => ({
      date: `2026-12-${String(i + 1).padStart(2, "0")}`,
      predicted_demand: 3,
      lower_bound: 1,
      upper_bound: 6,
    })),
    total_predicted_demand: 90,
    recommended_reorder_qty: 25,
    generated_at: "2026-11-27T10:00:00",
  };

  return {
    mockProductsData: {
      products: [
        {
          id: 1,
          name: "Laptop Pro X",
          sku: "LAP-PRO-X",
          stock_status: "in_stock",
          current_stock: 15,
        },
      ],
      pagination: { total: 1 },
    },
    mockForecastData: {
      forecasts: [forecastEntry],
      forecastEntry,
    },
  };
});

vi.mock("../services/api", () => ({
  forecastAPI: {
    list: vi.fn().mockResolvedValue({ data: mockForecastData }),
    getByProduct: vi.fn().mockResolvedValue({ data: mockForecastData.forecasts[0] }),
    generate: vi.fn().mockResolvedValue({ data: mockForecastData.forecasts[0] }),
  },
  productsAPI: {
    list: vi.fn().mockResolvedValue({ data: mockProductsData }),
    categories: vi.fn().mockResolvedValue({ data: { categories: [] } }),
  },
  default: { defaults: { headers: { common: {} } } },
}));

function renderForecasting() {
  return render(
    <MemoryRouter>
      <ForecastingPage />
    </MemoryRouter>
  );
}

describe("ForecastingPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders ML Demand Forecasting heading", async () => {
    renderForecasting();
    await waitFor(() => {
      expect(screen.getByText(/ml demand forecasting/i)).toBeInTheDocument();
    }, { timeout: 3000 });
  });

  it("renders product selector dropdown", async () => {
    renderForecasting();
    await waitFor(() => {
      const selects = document.querySelectorAll("select");
      expect(selects.length).toBeGreaterThan(0);
    }, { timeout: 3000 });
  });

  it("renders Regenerate Forecast button", async () => {
    renderForecasting();
    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: /regenerate forecast/i })
      ).toBeInTheDocument();
    }, { timeout: 3000 });
  });
});
