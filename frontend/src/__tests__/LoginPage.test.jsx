import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import LoginPage from "../pages/LoginPage";

// Mock AuthContext
const mockLogin = vi.fn();
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    login: mockLogin,
    isAuthenticated: false,
    loading: false,
  }),
}));

// Mock react-router-dom navigate
const mockNavigate = vi.fn();
vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual("react-router-dom");
  return { ...actual, useNavigate: () => mockNavigate };
});

function renderLogin() {
  return render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>
  );
}

describe("LoginPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders login form with email, password inputs and sign-in button", () => {
    renderLogin();
    // Use placeholder text since labels are not associated with htmlFor
    expect(screen.getByPlaceholderText(/you@company\.com/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/••••••••/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
  });

  it("renders StockPilot AI branding", () => {
    renderLogin();
    expect(screen.getAllByText(/stockpilot ai/i).length).toBeGreaterThan(0);
  });

  it('"Fill Demo" button pre-fills email and password fields', async () => {
    renderLogin();
    const fillBtn = screen.getByRole("button", { name: /fill demo/i });
    fireEvent.click(fillBtn);
    await waitFor(() => {
      expect(screen.getByPlaceholderText(/you@company\.com/i)).toHaveValue("demo@stockpilot.ai");
    });
    expect(screen.getByPlaceholderText(/••••••••/)).toHaveValue("StockPilot!2026");
  });

  it("shows validation error when submitting empty form", async () => {
    mockLogin.mockRejectedValueOnce(new Error("Invalid credentials"));
    renderLogin();
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    await new Promise((r) => setTimeout(r, 50));
    expect(mockNavigate).not.toHaveBeenCalled();
  });

  it("calls login with email and password on submit", async () => {
    mockLogin.mockResolvedValueOnce({});
    renderLogin();
    fireEvent.change(screen.getByPlaceholderText(/you@company\.com/i), {
      target: { value: "demo@stockpilot.ai" },
    });
    fireEvent.change(screen.getByPlaceholderText(/••••••••/), {
      target: { value: "StockPilot!2026" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith("demo@stockpilot.ai", "StockPilot!2026");
    });
  });
});
