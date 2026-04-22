import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { useState } from "react";
import { useCart } from "@/context/CartContext";
import { submitOrderRequest } from "@/lib/api";
import { toast } from "sonner";

const initial = { customer_name: "", phone: "", address: "" };

const sanitizePhone = (num) => (num || "").replace(/[^\d]/g, "");

const buildMessage = ({ items, customer, subtotal, delivery, grandTotal, orderId }) => {
  const lines = [];
  lines.push("Hi, I'd like to place an order from From The Farmer:");
  lines.push("");
  lines.push("Items:");
  items.forEach((i) => {
    lines.push(`- ${i.name} × ${i.quantity} (${i.unit}) — ₹${i.price * i.quantity}`);
  });
  lines.push("");
  lines.push(`Subtotal: ₹${subtotal}`);
  lines.push(`Delivery: ${delivery === 0 ? "Free" : `₹${delivery}`}`);
  lines.push(`Total: ₹${grandTotal}`);
  lines.push("");
  lines.push(`Name: ${customer.customer_name}`);
  lines.push(`Phone: ${customer.phone}`);
  lines.push(`Address: ${customer.address}`);
  if (orderId) lines.push(`Order ref: #${orderId.slice(0, 8)}`);
  lines.push("");
  lines.push("Please confirm availability and delivery.");
  return lines.join("\n");
};

const WhatsAppOrderDialog = ({ open, onOpenChange, settings, delivery, grandTotal }) => {
  const { items, totals, clear, setIsOpen } = useCart();
  const [form, setForm] = useState(initial);
  const [submitting, setSubmitting] = useState(false);

  const onChange = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const valid =
    form.customer_name.trim().length >= 2 &&
    form.phone.trim().length >= 7 &&
    form.address.trim().length >= 5 &&
    items.length > 0 &&
    !!settings?.whatsapp_number;

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!valid) return;
    setSubmitting(true);

    // Open an intermediate tab synchronously to preserve the user gesture (Safari popup-block safe).
    const newTab = window.open("about:blank", "_blank", "noopener,noreferrer");
    const waNumber = sanitizePhone(settings.whatsapp_number);

    try {
      const order = await submitOrderRequest({
        ...form,
        notes: `WhatsApp order`,
        items: items.map((i) => ({
          product_id: i.product_id,
          quantity: i.quantity,
        })),
      });

      // Use server-authoritative totals & items for the final WhatsApp message.
      const message = buildMessage({
        items: order.items,
        customer: form,
        subtotal: order.subtotal,
        delivery: order.delivery_fee,
        grandTotal: order.total,
        orderId: order.id,
      });
      const waUrl = `https://wa.me/${waNumber}?text=${encodeURIComponent(message)}`;

      if (newTab && !newTab.closed) {
        newTab.location.href = waUrl;
      } else {
        window.location.href = waUrl;
      }

      toast.success("Opening WhatsApp", {
        description: "Send the message to confirm your order.",
      });
      clear();
      setForm(initial);
      onOpenChange(false);
      setIsOpen(false);
    } catch (err) {
      if (newTab && !newTab.closed) newTab.close();
      toast.error("Could not place order", {
        description: err?.response?.data?.detail || "Please try again.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        className="bg-[#FAF7F2] border border-[#E8E2D9] max-w-lg p-0 overflow-hidden"
        data-testid="request-order-dialog"
      >
        <form onSubmit={onSubmit} className="p-8">
          <DialogHeader>
            <DialogTitle className="font-serif-display text-3xl text-[#3E2723]">
              Order on WhatsApp
            </DialogTitle>
            <DialogDescription className="text-[#8B7355] text-xs tracking-[0.2em] uppercase mt-2">
              No payment now · we&rsquo;ll confirm on chat
            </DialogDescription>
          </DialogHeader>

          <div className="mt-6 space-y-4">
            <div>
              <label className="label-eyebrow block mb-2">Full Name</label>
              <input
                data-testid="order-name-input"
                value={form.customer_name}
                onChange={onChange("customer_name")}
                required
                className="w-full bg-[#F7F4F0] border border-[#E8E2D9] focus:border-[#4A5D23] focus:outline-none px-4 py-3 text-[#3E2723] transition"
                placeholder="Meera Krishnan"
              />
            </div>
            <div>
              <label className="label-eyebrow block mb-2">Phone</label>
              <input
                data-testid="order-phone-input"
                value={form.phone}
                onChange={onChange("phone")}
                required
                inputMode="tel"
                className="w-full bg-[#F7F4F0] border border-[#E8E2D9] focus:border-[#4A5D23] focus:outline-none px-4 py-3 text-[#3E2723] transition"
                placeholder="+91 98..."
              />
            </div>
            <div>
              <label className="label-eyebrow block mb-2">Delivery Address</label>
              <textarea
                data-testid="order-address-input"
                value={form.address}
                onChange={onChange("address")}
                required
                rows={3}
                className="w-full bg-[#F7F4F0] border border-[#E8E2D9] focus:border-[#4A5D23] focus:outline-none px-4 py-3 text-[#3E2723] transition resize-none"
                placeholder="Flat, street, city, pincode"
              />
            </div>
          </div>

          <div className="mt-6 border-t border-[#E8E2D9] pt-4 space-y-1 text-sm text-[#3E2723]">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span>₹{totals.subtotal}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery</span>
              <span>{delivery === 0 ? "Free" : `₹${delivery}`}</span>
            </div>
            <div className="flex justify-between font-medium pt-1 border-t border-[#E8E2D9]">
              <span>Total ({totals.count} items)</span>
              <span>₹{grandTotal}</span>
            </div>
          </div>

          <button
            type="submit"
            disabled={!valid || submitting}
            data-testid="order-submit-btn"
            className="mt-6 w-full pill-btn disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {submitting ? "Opening WhatsApp..." : "Send order on WhatsApp"}
          </button>
          {!settings?.whatsapp_number && (
            <p className="mt-3 text-xs text-[#C45A45]">
              WhatsApp number not configured. Please contact support.
            </p>
          )}
        </form>
      </DialogContent>
    </Dialog>
  );
};

export default WhatsAppOrderDialog;
