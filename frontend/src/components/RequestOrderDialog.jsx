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
import { CheckCircle2 } from "lucide-react";

const initial = { customer_name: "", phone: "", address: "", notes: "" };

const RequestOrderDialog = ({ open, onOpenChange }) => {
  const { items, totals, clear, setIsOpen } = useCart();
  const [form, setForm] = useState(initial);
  const [submitting, setSubmitting] = useState(false);
  const [confirmation, setConfirmation] = useState(null);

  const onChange = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const valid =
    form.customer_name.trim().length >= 2 &&
    form.phone.trim().length >= 7 &&
    form.address.trim().length >= 5 &&
    items.length > 0;

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!valid) return;
    setSubmitting(true);
    try {
      const payload = {
        ...form,
        items: items.map((i) => ({
          product_id: i.product_id,
          name: i.name,
          price: i.price,
          quantity: i.quantity,
          unit: i.unit,
        })),
      };
      const order = await submitOrderRequest(payload);
      setConfirmation(order);
      clear();
      toast.success("Order request sent", {
        description: "We'll call you to confirm the batch.",
      });
    } catch (err) {
      toast.error("Could not submit", {
        description: err?.response?.data?.detail || "Please try again.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const onClose = (v) => {
    onOpenChange(v);
    if (!v) {
      if (confirmation) {
        setConfirmation(null);
        setForm(initial);
        setIsOpen(false);
      }
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent
        className="bg-[#F7F4F0] border border-[#E8E2D9] max-w-lg p-0 overflow-hidden"
        data-testid="request-order-dialog"
      >
        {confirmation ? (
          <div className="p-8" data-testid="order-confirmation">
            <div className="flex items-center gap-3 text-[#4A5D23]">
              <CheckCircle2 className="w-6 h-6" />
              <span className="label-eyebrow">Request received</span>
            </div>
            <h3 className="font-serif-display text-3xl text-[#3E2723] mt-4">
              Thank you, {confirmation.customer_name.split(" ")[0]}.
            </h3>
            <p className="mt-3 text-sm text-[#3E2723]/80 leading-relaxed">
              Your order <span className="font-mono">#{confirmation.id.slice(0, 8)}</span> is
              logged against phone {confirmation.phone}. A farm team member will call to
              confirm availability, harvest batch &amp; delivery window.
            </p>
            <div className="mt-6 border-t border-[#E8E2D9] pt-4 text-sm text-[#3E2723]">
              <div className="flex justify-between">
                <span>Items</span>
                <span>{confirmation.items.reduce((s, i) => s + i.quantity, 0)}</span>
              </div>
              <div className="flex justify-between font-medium mt-1">
                <span>Total</span>
                <span>₹{confirmation.total}</span>
              </div>
            </div>
            <button
              onClick={() => onClose(false)}
              data-testid="confirmation-close-btn"
              className="mt-8 w-full pill-btn"
            >
              Close
            </button>
          </div>
        ) : (
          <form onSubmit={onSubmit} className="p-8">
            <DialogHeader>
              <DialogTitle className="font-serif-display text-3xl text-[#3E2723]">
                Request this order
              </DialogTitle>
              <DialogDescription className="text-[#8B7355] text-xs tracking-[0.2em] uppercase mt-2">
                No payment now · we&rsquo;ll call to confirm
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
              <div>
                <label className="label-eyebrow block mb-2">Notes (optional)</label>
                <input
                  data-testid="order-notes-input"
                  value={form.notes}
                  onChange={onChange("notes")}
                  className="w-full bg-[#F7F4F0] border border-[#E8E2D9] focus:border-[#4A5D23] focus:outline-none px-4 py-3 text-[#3E2723] transition"
                  placeholder="Preferred delivery window"
                />
              </div>
            </div>

            <div className="mt-6 border-t border-[#E8E2D9] pt-4 flex justify-between text-sm text-[#3E2723]">
              <span>Total ({totals.count} items)</span>
              <span className="font-medium">₹{totals.subtotal}</span>
            </div>

            <button
              type="submit"
              disabled={!valid || submitting}
              data-testid="order-submit-btn"
              className="mt-6 w-full pill-btn disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {submitting ? "Sending..." : "Send request"}
            </button>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
};

export default RequestOrderDialog;
