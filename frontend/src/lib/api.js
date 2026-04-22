import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

export const ADMIN_TOKEN_KEY = "ftf_admin_token_v1";

const readAdminToken = () => {
  try {
    return localStorage.getItem(ADMIN_TOKEN_KEY) || "";
  } catch {
    return "";
  }
};

export const api = axios.create({ baseURL: API, timeout: 15000 });

// Admin-aware instance — automatically attaches token from localStorage.
export const adminApi = axios.create({ baseURL: API, timeout: 15000 });
adminApi.interceptors.request.use((config) => {
  const token = readAdminToken();
  if (token) config.headers["X-Admin-Token"] = token;
  return config;
});

// Public
export const fetchProducts = async (params = {}) => {
  const { data } = await api.get("/products", { params });
  return data;
};

export const fetchProduct = async (slug) => {
  const { data } = await api.get(`/products/${slug}`);
  return data;
};

export const submitOrderRequest = async (payload) => {
  const { data } = await api.post("/orders/request", payload);
  return data;
};

export const fetchSettings = async () => {
  const { data } = await api.get("/settings");
  return data;
};

// Admin
export const adminLogin = async (token) => {
  const { data } = await axios.post(
    `${API}/admin/login`,
    {},
    { headers: { "X-Admin-Token": token } }
  );
  return data;
};

export const saveAdminToken = (token) => {
  localStorage.setItem(ADMIN_TOKEN_KEY, token);
};

export const clearAdminToken = () => {
  localStorage.removeItem(ADMIN_TOKEN_KEY);
};

export const hasAdminToken = () => !!readAdminToken();

export const adminListProducts = async () => {
  const { data } = await adminApi.get("/products", { params: { include_inactive: true } });
  return data;
};

export const adminUpdateProduct = async (id, payload) => {
  const { data } = await adminApi.patch(`/products/${id}`, payload);
  return data;
};

export const adminUpdateSettings = async (payload) => {
  const { data } = await adminApi.patch("/settings", payload);
  return data;
};

export const adminListOrders = async (params = {}) => {
  const { data } = await adminApi.get("/admin/orders", { params });
  return data;
};

export const adminUpdateOrderStatus = async (id, status) => {
  const { data } = await adminApi.patch(`/admin/orders/${id}/status`, { status });
  return data;
};

// Kept for any external consumers — delegates to admin path.
export const updateSettings = adminUpdateSettings;
export const updateProduct = adminUpdateProduct;
