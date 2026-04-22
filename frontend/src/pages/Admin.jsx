import { useEffect, useState } from "react";
import { fetchProducts, fetchSettings, updateProduct, updateSettings } from "@/lib/api";
import { toast } from "sonner";

const AdminRow = ({ product, onSaved }) => {
  const [price, setPrice] = useState(product.price);
  const [stock, setStock] = useState(product.stock_qty ?? 0);
  const [active, setActive] = useState(product.is_active !== false);
  const [saving, setSaving] = useState(false);

  const dirty =
    price !== product.price ||
    stock !== (product.stock_qty ?? 0) ||
    active !== (product.is_active !== false);

  const onSave = async () => {
    setSaving(true);
    try {
      const updated = await updateProduct(product.id, {
        price: Number(price),
        stock_qty: Number(stock),
        is_active: active,
      });
      toast.success(`Updated ${updated.name}`);
      onSaved(updated);
    } catch (err) {
      toast.error("Save failed", { description: err?.response?.data?.detail || "" });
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
        <div className="text-xs text-[#8B7355]">{product.farmer_name} · {product.village}</div>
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

const Admin = () => {
  const [products, setProducts] = useState([]);
  const [settings, setSettings] = useState(null);
  const [settingsDraft, setSettingsDraft] = useState(null);
  const [loading, setLoading] = useState(true);
  const [savingSettings, setSavingSettings] = useState(false);

  const load = async () => {
    setLoading(true);
    const [p, s] = await Promise.all([
      fetchProducts({ include_inactive: true }),
      fetchSettings(),
    ]);
    setProducts(p);
    setSettings(s);
    setSettingsDraft(s);
    setLoading(false);
  };

  useEffect(() => {
    load();
  }, []);

  const onProductSaved = (updated) => {
    setProducts((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
  };

  const onSettingsSave = async (e) => {
    e.preventDefault();
    setSavingSettings(true);
    try {
      const updated = await updateSettings({
        free_delivery_threshold: Number(settingsDraft.free_delivery_threshold),
        delivery_fee: Number(settingsDraft.delivery_fee),
        whatsapp_number: settingsDraft.whatsapp_number.trim(),
      });
      setSettings(updated);
      setSettingsDraft(updated);
      toast.success("Settings saved");
    } catch (err) {
      toast.error("Could not save settings");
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

  return (
    <div
      data-testid="admin-page"
      className="pt-28 md:pt-32 pb-20 bg-[#F7F4F0] min-h-screen"
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-12">
        <div className="label-eyebrow">Admin</div>
        <h1 className="font-serif-display text-[#3E2723] text-4xl md:text-5xl leading-[1] mt-3">
          Farm control room.
        </h1>
        <p className="mt-3 text-sm text-[#8B7355]">
          Quick inventory &amp; delivery settings. MVP — no auth.
        </p>

        {/* Settings */}
        <section className="mt-10 bg-[#FAF7F2] border border-[#E8E2D9] p-6 md:p-8 shadow-sm">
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
                  setSettingsDraft({ ...settingsDraft, whatsapp_number: e.target.value })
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

export default Admin;
