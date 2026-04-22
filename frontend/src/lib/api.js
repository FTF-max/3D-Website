import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

// Public axios — still sends cookies (some public endpoints check session optionally).
export const api = axios.create({
  baseURL: API,
  timeout: 15000,
  withCredentials: true,
});

// Admin axios — identical; httpOnly cookie carries the session.
export const adminApi = axios.create({
  baseURL: API,
  timeout: 15000,
  withCredentials: true,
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

// Auth
export const authLogin = async (username, password) => {
  const { data } = await adminApi.post("/auth/login", { username, password });
  return data;
};

export const authLogout = async () => {
  await adminApi.post("/auth/logout");
};

export const authMe = async () => {
  const { data } = await adminApi.get("/auth/me");
  return data;
};

// Admin (cookie-authenticated)
export const adminListProducts = async () => {
  const { data } = await adminApi.get("/products", {
    params: { include_inactive: true },
  });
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
