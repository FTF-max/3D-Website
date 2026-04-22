import { useEffect, useState } from "react";
import {
  adminListProducts,
  adminListOrders,
  fetchSettings,
  adminUpdateProduct,
  adminUpdateSettings,
  adminUpdateOrderStatus,
  authLogin,
  authLogout,
  authMe,
} from "@/lib/api";
import { toast } from "sonner";
import { LogOut, RefreshCw } from "lucide-react";

const formatApiError = (detail) => {
  if (detail == null) return "Something went wrong. Please try again.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail
      .map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e)))
      .filter(Boolean)
      .join(" ");
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
};

/* -------------------- Login -------------------- */
const AdminLogin = ({ onSuccess }) => {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const onSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const user = await authLogin(username.trim(), password);
      toast.success(`Signed in as ${user.username}`);
      onSuccess(user);
    } catch (err) {
      setError(formatApiError(err?.response?.data?.detail) || "Sign-in failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="pt-32 min-h-[80vh] bg-[#F7F4F0] px-6"
      data-testid="admin-login-screen"
    >
      <div className="max-w-md mx-auto bg-[#FAF7F2] border border-[#E8E2D9] p-8 shadow-sm">
        <div className="label-eyebrow">Admin</div>
        <h1 className="font-serif-display text-[#3E2723] text-3xl mt-3">Sign in</h1>
        <p className="mt-3 text-sm text-[#8B7355]">
          Sign in to manage inventory &amp; orders.
        </p>
        <form onSubmit={onSubmit} className="mt-6 space-y-4">
          <div>
            <label className="label-eyebrow block mb-2">Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              data-testid="admin-username-input"
              required
              autoFocus
              autoComplete="username"
              className="w-full bg-[#F7F4F0] border border-[#E8E2D9] focus:border-[#4A5D23] focus:outline-none px-4 py-3 text-[#3E2723] transition"
              placeholder="admin"
            />
          </div>
          <div>
            <label className="label-eyebrow block mb-2">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              data-testid="admin-password-input"
              required
              autoComplete="current-password"
              className="w-full bg-[#F7F4F0] border border-[#E8E2D9] focus:border-[#4A5D23] focus:outline-none px-4 py-3 text-[#3E2723] transition"
              placeholder="Enter password"
            />
          </div>
          {error && (
            <p className="text-sm text-[#C45A45]" data-testid="admin-login-error">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={loading || !username.trim() || !password}
            data-testid="admin-login-submit"
            className="w-full pill-btn disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </div>
    </div>
  );
};

/* -------------------- Product row -------------------- */
const AdminRow = ({ product, onSaved }) => {
  const [price, setPrice] = useState(product.price);
  const [stock, setStock] = useState(product.stock_qty ?? 0);
  const [active, setActive] = useState(product.is_active !== false);
  const [saving, setSaving] = useState(false);

  const dirty =
    Number(price) !== product.price ||
    Number(stock) !== (product.stock_qty ?? 0) ||
    active !== (product.is_active !== false);

  const onSave = async () => {
    setSaving(true);
    try {
      const updated = await adminUpdateProduct(product.id, {
        price: Number(price),
        stock_qty: Number(stock),
        is_active: active,
      });
      toast.success(`Updated ${updated.name}`);
      onSaved(updated);
    } catch (err) {
      toast.error("Save failed", {
        description: formatApiError(err?.response?.data?.detail),
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <tr
      data-testid={`admin-row-${product.slug}`}
      className="border-b border-[#E8E2D9] hover:bg-[#FAF7F2]"
    >
      <td className="px-4 py-3 text-sm text-[#3E2723]">
        <div className="font-medium">{product.name}</div>
        <div className="text-xs text-[#8B7355]">
          {product.farmer_name} · {product.village}
        </div>
      </td>
      <td className="px-4 py-3">
        <input
          type="number"
          value={price}
          onChange={(e) => setPrice(e.target.value)}
          data-testid={`admin-price-${product.slug}`}
          className="w-24 bg-[#F7F4F0] border border-[#E8E2D9] px-2 py-1 text-sm text-[#3E2723] focus:border-[#4A5D23] focus:outline-none"
        />
      </td>
      <td className="px-4 py-3">
        <input
          type="number"
          value={stock}
          onChange={(e) => setStock(e.target.value)}
          data-testid={`admin-stock-${product.slug}`}
          className="w-20 bg-[#F7F4F0] border border-[#E8E2D9] px-2 py-1 text-sm text-[#3E2723] focus:border-[#4A5D23] focus:outline-none"
        />
      </td>
      <td className="px-4 py-3 text-center">
        <input
          type="checkbox"
          checked={active}
          onChange={(e) => setActive(e.target.checked)}
          data-testid={`admin-active-${product.slug}`}
          className="w-4 h-4 accent-[#4A5D23]"
        />
      </td>
      <td className="px-4 py-3">
        <button
          onClick={onSave}
          disabled={!dirty || saving}
          data-testid={`admin-save-${product.slug}`}
          className="px-4 py-1.5 rounded-full bg-[#3E2723] text-[#F7F4F0] text-xs uppercase tracking-wider hover:bg-[#4A5D23] transition disabled:opacity-40 disabled:cursor-not-allowed"
        >
          {saving ? "Saving..." : "Save"}
        </button>
      </td>
    </tr>
  );
};

/* -------------------- Order card -------------------- */
const STATUS_COLORS = {
  requested: "bg-[#DDA77B] text-[#3E2723]",
  confirmed: "bg-[#4A5D23] text-[#F7F4F0]",
  delivered: "bg-[#3E2723] text-[#F7F4F0]",
  cancelled: "bg-[#C45A45] text-[#F7F4F0]",
};

const OrderCard = ({ order, onStatusChange }) => {
  const [busy, setBusy] = useState(null);
  const updateStatus = async (status) => {
    setBusy(status);
    try {
      const updated = await adminUpdateOrderStatus(order.id, status);
      onStatusChange(updated);
      toast.success(`Marked ${status}`);
    } catch {
      toast.error("Could not update status");
    } finally {
      setBusy(null);
    }
  };

  const created = new Date(order.created_at);
  const when = isNaN(created.getTime())
    ? order.created_at
    : created.toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });

  return (
    <div
      data-testid={`order-row-${order.id}`}
      className="border border-[#E8E2D9] bg-[#FAF7F2] p-5"
    >
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div className="min-w-0">
          <div className="font-serif-display text-xl text-[#3E2723]">
            {order.customer_name}
          </div>
          <div className="text-xs text-[#8B7355] mt-0.5">
            {when} · #{order.id.slice(0, 8)}
          </div>
          <div className="text-sm text-[#3E2723] mt-2">
            <span className="font-medium">Phone:</span>{" "}
            <a
              href={`tel:${order.phone}`}
              className="underline decoration-[#DDA77B] underline-offset-2"
            >
              {order.phone}
            </a>
          </div>
          <div className="text-sm text-[#3E2723] mt-1">
            <span className="font-medium">Address:</span> {order.address}
          </div>
          {order.notes && (
            <div className="text-xs text-[#8B7355] mt-1 italic">{order.notes}</div>
          )}
        </div>
        <div className="flex flex-col items-end gap-2">
          <span
            data-testid={`order-status-${order.id}`}
            className={`px-3 py-1 text-[11px] tracking-[0.2em] uppercase font-semibold ${
              STATUS_COLORS[order.status] || "bg-[#E8E2D9] text-[#3E2723]"
            }`}
          >
            {order.status}
          </span>
          <div className="text-right">
            <div className="text-[11px] text-[#8B7355] uppercase tracking-wider">
              Total
            </div>
            <div className="text-lg font-medium text-[#3E2723]">₹{order.total}</div>
          </div>
        </div>
      </div>

      <ul className="mt-4 divide-y divide-[#E8E2D9] border-t border-[#E8E2D9]">
        {order.items.map((i, idx) => (
          <li
            key={`${order.id}-${idx}`}
            className="flex justify-between py-2 text-sm text-[#3E2723]"
          >
            <span>
              {i.name} <span className="text-[#8B7355]">× {i.quantity}</span>
              <span className="text-[11px] text-[#8B7355] ml-2">({i.unit})</span>
            </span>
            <span>₹{i.price * i.quantity}</span>
          </li>
        ))}
      </ul>

      <div className="mt-4 flex items-center justify-between gap-3 flex-wrap text-xs text-[#8B7355]">
        <div>
          Subtotal ₹{order.subtotal} · Delivery{" "}
          {order.delivery_fee === 0 ? "Free" : `₹${order.delivery_fee}`}
        </div>
        <div className="flex gap-2 flex-wrap">
          {order.status !== "confirmed" && (
            <button
              onClick={() => updateStatus("confirmed")}
              disabled={busy !== null}
              data-testid={`order-confirm-${order.id}`}
              className="px-3 py-1.5 text-[11px] uppercase tracking-wider rounded-full border border-[#4A5D23] text-[#4A5D23] hover:bg-[#4A5D23] hover:text-[#F7F4F0] transition disabled:opacity-40"
            >
              {busy === "confirmed" ? "..." : "Confirm"}
            </button>
          )}
          {order.status !== "delivered" && (
            <button
              onClick={() => updateStatus("delivered")}
              disabled={busy !== null}
              data-testid={`order-deliver-${order.id}`}
              className="px-3 py-1.5 text-[11px] uppercase tracking-wider rounded-full border border-[#3E2723] text-[#3E2723] hover:bg-[#3E2723] hover:text-[#F7F4F0] transition disabled:opacity-40"
            >
              {busy === "delivered" ? "..." : "Delivered"}
            </button>
          )}
          {order.status !== "cancelled" && (
            <button
              onClick={() => updateStatus("cancelled")}
              disabled={busy !== null}
              data-testid={`order-cancel-${order.id}`}
              className="px-3 py-1.5 text-[11px] uppercase tracking-wider rounded-full border border-[#C45A45] text-[#C45A45] hover:bg-[#C45A45] hover:text-[#F7F4F0] transition disabled:opacity-40"
            >
              {busy === "cancelled" ? "..." : "Cancel"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

/* -------------------- Dashboard -------------------- */
const AdminDashboard = ({ admin, onLogout }) => {
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [settings, setSettings] = useState(null);
  const [settingsDraft, setSettingsDraft] = useState(null);
  const [loading, setLoading] = useState(true);
  const [savingSettings, setSavingSettings] = useState(false);
  const [reloadingOrders, setReloadingOrders] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [p, s, o] = await Promise.all([
        adminListProducts(),
        fetchSettings(),
        adminListOrders({ limit: 50 }),
      ]);
      setProducts(p);
      setSettings(s);
      setSettingsDraft(s);
      setOrders(o);
    } catch (err) {
      if (err?.response?.status === 401) {
        toast.error("Session expired");
        onLogout();
      }
    } finally {
      setLoading(false);
    }
  };

  const reloadOrders = async () => {
    setReloadingOrders(true);
    try {
      const o = await adminListOrders({ limit: 50 });
      setOrders(o);
    } finally {
      setReloadingOrders(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const onProductSaved = (updated) =>
    setProducts((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));

  const onOrderChanged = (updated) =>
    setOrders((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));

  const onSettingsSave = async (e) => {
    e.preventDefault();
    setSavingSettings(true);
    try {
      const updated = await adminUpdateSettings({
        free_delivery_threshold: Number(settingsDraft.free_delivery_threshold),
        delivery_fee: Number(settingsDraft.delivery_fee),
        whatsapp_number: settingsDraft.whatsapp_number.trim(),
      });
      setSettings(updated);
      setSettingsDraft(updated);
      toast.success("Settings saved");
    } catch (err) {
      toast.error("Could not save settings", {
        description: formatApiError(err?.response?.data?.detail),
      });
    } finally {
      setSavingSettings(false);
    }
  };

  if (loading) {
    return (
      <div
        className="pt-32 min-h-[70vh] text-center text-[#8B7355] text-xs tracking-widest uppercase"
        data-testid="admin-loading"
      >
        Loading admin…
      </div>
    );
  }

  const settingsDirty =
    settings &&
    settingsDraft &&
    (Number(settingsDraft.free_delivery_threshold) !== settings.free_delivery_threshold ||
      Number(settingsDraft.delivery_fee) !== settings.delivery_fee ||
      settingsDraft.whatsapp_number !== settings.whatsapp_number);

  const pendingCount = orders.filter((o) => o.status === "requested").length;

  return (
    <div
      data-testid="admin-page"
      className="pt-28 md:pt-32 pb-20 bg-[#F7F4F0] min-h-screen"
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-12">
        <div className="flex items-start justify-between flex-wrap gap-4">
          <div>
            <div className="label-eyebrow">Admin · {admin?.username}</div>
            <h1 className="font-serif-display text-[#3E2723] text-4xl md:text-5xl leading-[1] mt-3">
              Farm control room.
            </h1>
            <p className="mt-3 text-sm text-[#8B7355]">
              Orders · inventory · delivery settings.
            </p>
          </div>
          <button
            onClick={onLogout}
            data-testid="admin-logout"
            className="inline-flex items-center gap-2 px-4 py-2 border border-[#3E2723] text-[#3E2723] text-xs uppercase tracking-wider rounded-full hover:bg-[#3E2723] hover:text-[#F7F4F0] transition"
          >
            <LogOut className="w-3.5 h-3.5" /> Sign out
          </button>
        </div>

        {/* Orders */}
        <section className="mt-10">
          <div className="flex items-center justify-between gap-3 mb-4">
            <div>
              <div className="label-eyebrow">Incoming orders</div>
              <h2 className="font-serif-display text-[#3E2723] text-2xl mt-1">
                {orders.length} orders · {pendingCount} pending
              </h2>
            </div>
            <button
              onClick={reloadOrders}
              disabled={reloadingOrders}
              data-testid="admin-orders-refresh"
              className="inline-flex items-center gap-2 px-4 py-2 text-xs uppercase tracking-wider text-[#3E2723] border border-[#E8E2D9] rounded-full hover:bg-[#FAF7F2] disabled:opacity-40"
            >
              <RefreshCw
                className={`w-3.5 h-3.5 ${reloadingOrders ? "animate-spin" : ""}`}
              />
              Refresh
            </button>
          </div>
          {orders.length === 0 ? (
            <div
              className="bg-[#FAF7F2] border border-[#E8E2D9] p-8 text-center text-[#8B7355] text-sm"
              data-testid="admin-orders-empty"
            >
              No orders yet. They&rsquo;ll appear here the moment a customer sends one via WhatsApp.
            </div>
          ) : (
            <div
              className="grid grid-cols-1 lg:grid-cols-2 gap-4"
              data-testid="admin-orders-list"
            >
              {orders.map((o) => (
                <OrderCard key={o.id} order={o} onStatusChange={onOrderChanged} />
              ))}
            </div>
          )}
        </section>

        {/* Settings */}
        <section className="mt-12 bg-[#FAF7F2] border border-[#E8E2D9] p-6 md:p-8 shadow-sm">
          <div className="label-eyebrow">Delivery &amp; WhatsApp</div>
          <form
            onSubmit={onSettingsSave}
            className="mt-4 grid grid-cols-1 md:grid-cols-4 gap-4 items-end"
            data-testid="admin-settings-form"
          >
            <div>
              <label className="text-xs text-[#8B7355] uppercase tracking-wider block mb-1.5">
                Free delivery threshold (₹)
              </label>
              <input
                type="number"
                value={settingsDraft.free_delivery_threshold}
                onChange={(e) =>
                  setSettingsDraft({
                    ...settingsDraft,
                    free_delivery_threshold: e.target.value,
                  })
                }
                data-testid="admin-threshold"
                className="w-full bg-[#F7F4F0] border border-[#E8E2D9] px-3 py-2 text-sm focus:border-[#4A5D23] focus:outline-none"
              />
            </div>
            <div>
              <label className="text-xs text-[#8B7355] uppercase tracking-wider block mb-1.5">
                Delivery fee (₹)
              </label>
              <input
                type="number"
                value={settingsDraft.delivery_fee}
                onChange={(e) =>
                  setSettingsDraft({ ...settingsDraft, delivery_fee: e.target.value })
                }
                data-testid="admin-delivery-fee"
                className="w-full bg-[#F7F4F0] border border-[#E8E2D9] px-3 py-2 text-sm focus:border-[#4A5D23] focus:outline-none"
              />
            </div>
            <div>
              <label className="text-xs text-[#8B7355] uppercase tracking-wider block mb-1.5">
                WhatsApp number
              </label>
              <input
                type="text"
                value={settingsDraft.whatsapp_number}
                onChange={(e) =>
                  setSettingsDraft({
                    ...settingsDraft,
                    whatsapp_number: e.target.value,
                  })
                }
                data-testid="admin-whatsapp"
                className="w-full bg-[#F7F4F0] border border-[#E8E2D9] px-3 py-2 text-sm focus:border-[#4A5D23] focus:outline-none"
              />
            </div>
            <div>
              <button
                type="submit"
                disabled={!settingsDirty || savingSettings}
                data-testid="admin-settings-save"
                className="pill-btn w-full disabled:opacity-40 disabled:cursor-not-allowed"
              >
                {savingSettings ? "Saving..." : "Save settings"}
              </button>
            </div>
          </form>
        </section>

        {/* Products */}
        <section className="mt-10 bg-[#FAF7F2] border border-[#E8E2D9] shadow-sm">
          <div className="px-6 pt-6 pb-3">
            <div className="label-eyebrow">Products</div>
            <h2 className="font-serif-display text-[#3E2723] text-2xl mt-2">
              {products.length} products
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full" data-testid="admin-products-table">
              <thead>
                <tr className="text-xs uppercase tracking-[0.15em] text-[#8B7355] bg-[#F7F4F0]">
                  <th className="px-4 py-3 text-left font-semibold">Product</th>
                  <th className="px-4 py-3 text-left font-semibold">Price (₹)</th>
                  <th className="px-4 py-3 text-left font-semibold">Stock</th>
                  <th className="px-4 py-3 text-center font-semibold">Active</th>
                  <th className="px-4 py-3 text-left font-semibold">Action</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <AdminRow key={p.id} product={p} onSaved={onProductSaved} />
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
};

/* -------------------- Gate -------------------- */
const Admin = () => {
  const [admin, setAdmin] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    authMe()
      .then(setAdmin)
      .catch(() => setAdmin(null))
      .finally(() => setChecking(false));
  }, []);

  const onLogout = async () => {
    try {
      await authLogout();
    } catch {
      // ignore
    }
    setAdmin(null);
    toast.success("Signed out");
  };

  if (checking) {
    return (
      <div
        className="pt-32 min-h-[70vh] text-center text-[#8B7355] text-xs tracking-widest uppercase"
        data-testid="admin-checking-session"
      >
        Checking session…
      </div>
    );
  }

  if (!admin) return <AdminLogin onSuccess={setAdmin} />;
  return <AdminDashboard admin={admin} onLogout={onLogout} />;
};

export default Admin;
