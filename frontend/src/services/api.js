import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5002/api";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("stockpilot_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !error.config?.url?.includes("/auth/login")) {
      localStorage.removeItem("stockpilot_token");
      localStorage.removeItem("stockpilot_user");
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  register: (payload) => api.post("/auth/register", payload),
  login: (payload) => api.post("/auth/login", payload),
  me: () => api.get("/auth/me"),
};

export const dashboardAPI = {
  stats: () => api.get("/dashboard/stats"),
};

export const productsAPI = {
  list: (params) => api.get("/products", { params }),
  get: (id) => api.get(`/products/${id}`),
  create: (payload) => api.post("/products", payload),
  update: (id, payload) => api.put(`/products/${id}`, payload),
  remove: (id) => api.delete(`/products/${id}`),
  categories: () => api.get("/products/categories"),
  createCategory: (payload) => api.post("/products/categories", payload),
  exportCsv: () => api.get("/products/export", { responseType: "blob" }),
  importCsv: (csvContent) => api.post("/products/import", { csv_content: csvContent }),
};

export const inventoryAPI = {
  overview: () => api.get("/inventory"),
  stockIn: (payload) => api.post("/inventory/stock-in", payload),
  stockOut: (payload) => api.post("/inventory/stock-out", payload),
  transactions: (params) => api.get("/inventory/transactions", { params }),
  purchaseOrders: () => api.get("/inventory/purchase-orders"),
  createPurchaseOrder: (payload) => api.post("/inventory/purchase-orders", payload),
  receivePurchaseOrder: (id) => api.put(`/inventory/purchase-orders/${id}/receive`),
};

export const salesAPI = {
  list: (params) => api.get("/sales", { params }),
  get: (id) => api.get(`/sales/${id}`),
  create: (payload) => api.post("/sales", payload),
  exportCsv: () => api.get("/sales/export", { responseType: "blob" }),
};

export const suppliersAPI = {
  list: () => api.get("/suppliers"),
  get: (id) => api.get(`/suppliers/${id}`),
  create: (payload) => api.post("/suppliers", payload),
  update: (id, payload) => api.put(`/suppliers/${id}`, payload),
  remove: (id) => api.delete(`/suppliers/${id}`),
};

export const forecastAPI = {
  list: () => api.get("/forecast"),
  getByProduct: (productId) => api.get(`/forecast/${productId}`),
  generate: (payload) => api.post("/forecast/generate", payload),
};

export const analyticsAPI = {
  overview: (params) => api.get("/analytics/overview", { params }),
  sales: (params) => api.get("/analytics/sales", { params }),
  products: (params) => api.get("/analytics/products", { params }),
};

export const alertsAPI = {
  list: (params) => api.get("/alerts", { params }),
  resolve: (id) => api.put(`/alerts/${id}/resolve`),
};

export default api;
