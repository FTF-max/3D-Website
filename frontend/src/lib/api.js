import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

export const api = axios.create({ baseURL: API, timeout: 15000 });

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

export const updateSettings = async (payload) => {
  const { data } = await api.patch("/settings", payload);
  return data;
};

export const updateProduct = async (id, payload) => {
  const { data } = await api.patch(`/products/${id}`, payload);
  return data;
};
