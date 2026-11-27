import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ProductsPage from "../pages/ProductsPage";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    user: { business_name: "Demo Corp", email: "demo@stockpilot.ai" },
    isAuthenticated: true,
  }),
}));

const { mockProductsData, mockCategoriesData, mockSuppliersData } = vi.hoisted(() => ({
  mockProductsData: {
    products: [
      {
        id: 1,
        name: "Laptop Pro X",
        sku: "LAP-PRO-X",
        category_name: "Electronics",
        current_stock: 15,
        min_stock_threshold: 5,
        selling_price: 1499.99,
        stock_status: "in_stock",
        supplier_name: "TechCorp",
        updated_at: "2026-11-01T10:00:00",
      },
    ],
    pagination: { total: 1, page: 1, per_page: 20, pages: 1 },
  },
  mockCategoriesData: { categories: [{ id: 1, name: "Electronics" }] },
  mockSuppliersData: { suppliers: [{ id: 1, name: "TechCorp" }] },
}));

vi.mock("../services/api", () => ({
  productsAPI: {
    list: vi.fn().mockResolvedValue({ data: mockProductsData }),
    categories: vi.fn().mockResolvedValue({ data: mockCategoriesData }),
  },
  suppliersAPI: {
    list: vi.fn().mockResolvedValue({ data: mockSuppliersData }),
  },
  default: { defaults: { headers: { common: {} } } },
}));

function renderProducts() {
  return render(
    <MemoryRouter>
      <ProductsPage />
    </MemoryRouter>
  );
}

describe("ProductsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders Products Catalog heading", async () => {
    renderProducts();
    await waitFor(() => {
      expect(screen.getByText(/products catalog/i)).toBeInTheDocument();
    }, { timeout: 3000 });
  });

  it("renders Add Product button", async () => {
    renderProducts();
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /add product/i })).toBeInTheDocument();
    }, { timeout: 3000 });
  });

  it("renders search input", async () => {
    renderProducts();
    await waitFor(() => {
      expect(screen.getByPlaceholderText(/search/i)).toBeInTheDocument();
    }, { timeout: 3000 });
  });

  it("renders product rows from API data", async () => {
    renderProducts();
    await waitFor(() => {
      expect(screen.getByText("Laptop Pro X")).toBeInTheDocument();
    }, { timeout: 3000 });
    expect(screen.getByText("LAP-PRO-X")).toBeInTheDocument();
  });

  it("renders CSV export button", async () => {
    renderProducts();
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /export/i })).toBeInTheDocument();
    }, { timeout: 3000 });
  });
});
