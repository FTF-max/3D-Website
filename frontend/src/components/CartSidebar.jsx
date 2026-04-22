import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from "@/components/ui/sheet";
import { useCart } from "@/context/CartContext";
import { Minus, Plus, X } from "lucide-react";
import { useEffect, useState } from "react";
import WhatsAppOrderDialog from "@/components/WhatsAppOrderDialog";
import { fetchSettings } from "@/lib/api";

const CartSidebar = () => {
  const { isOpen, setIsOpen, items, updateQty, removeItem, totals } = useCart();
  const [showOrder, setShowOrder] = useState(false);
  const [settings, setSettings] = useState(null);

  useEffect(() => {
    fetchSettings().then(setSettings).catch(() => {});
  }, [isOpen]);

  const threshold = settings?.free_delivery_threshold ?? 0;
  const fee = settings?.delivery_fee ?? 0;
  const isFree = totals.subtotal >= threshold;
  const delivery = items.length === 0 ? 0 : isFree ? 0 : fee;
  const grandTotal = totals.subtotal + delivery;

  return (
    <>
      <Sheet open={isOpen} onOpenChange={setIsOpen}>
        <SheetContent
          side="right"
          className="bg-[#FAF7F2] border-l border-[#E8E2D9] w-full sm:max-w-md p-0 flex flex-col"
          data-testid="cart-sheet"
        >
          <SheetHeader className="px-6 pt-6 pb-4 border-b border-[#E8E2D9]">
            <SheetTitle className="font-serif-display text-[#3E2723] text-3xl">
              Your basket
            </SheetTitle>
            <SheetDescription className="text-[#8B7355] text-xs tracking-[0.2em] uppercase">
              {totals.count} {totals.count === 1 ? "item" : "items"} · ₹{totals.subtotal}
            </SheetDescription>
          </SheetHeader>

          <div className="flex-1 overflow-y-auto px-6 py-4 no-scrollbar">
            {items.length === 0 ? (
              <div
                className="h-full flex flex-col items-center justify-center text-center py-20"
                data-testid="cart-empty"
              >
                <div className="font-serif-display text-2xl text-[#3E2723]">
                  The basket is empty.
                </div>
                <p className="mt-3 text-sm text-[#8B7355] max-w-[240px]">
                  Walk through the farm and pick what looks good.
                </p>
              </div>
            ) : (
              <ul className="divide-y divide-[#E8E2D9]">
                {items.map((i) => (
                  <li
                    key={i.product_id}
                    data-testid={`cart-item-${i.slug}`}
                    className="flex gap-4 py-4"
                  >
                    <img
                      src={i.image_url}
                      alt={i.name}
                      className="w-20 h-20 object-cover border border-[#E8E2D9]"
                    />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <div className="font-serif-display text-[#3E2723] text-lg leading-tight">
                          {i.name}
                        </div>
                        <button
                          onClick={() => removeItem(i.product_id)}
                          data-testid={`cart-remove-${i.slug}`}
                          className="text-[#8B7355] hover:text-[#C45A45]"
                          aria-label="Remove"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </div>
                      <div className="text-[11px] uppercase tracking-wider text-[#8B7355] mt-0.5">
                        {i.unit} · ₹{i.price}
                      </div>
                      <div className="mt-3 inline-flex items-center border border-[#E8E2D9] rounded-full">
                        <button
                          onClick={() => updateQty(i.product_id, i.quantity - 1)}
                          data-testid={`cart-dec-${i.slug}`}
                          className="w-8 h-8 flex items-center justify-center text-[#3E2723] hover:bg-[#E8E2D9]/50 rounded-l-full"
                        >
                          <Minus className="w-3 h-3" />
                        </button>
                        <span className="w-8 text-center text-sm">{i.quantity}</span>
                        <button
                          onClick={() => updateQty(i.product_id, i.quantity + 1)}
                          data-testid={`cart-inc-${i.slug}`}
                          className="w-8 h-8 flex items-center justify-center text-[#3E2723] hover:bg-[#E8E2D9]/50 rounded-r-full"
                        >
                          <Plus className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                    <div className="text-right text-[#3E2723] font-medium">
                      ₹{i.price * i.quantity}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {items.length > 0 && (
            <div className="border-t border-[#E8E2D9] px-6 py-5 space-y-2 bg-[#FAF7F2]">
              <div className="flex justify-between text-sm text-[#3E2723]">
                <span>Subtotal</span>
                <span>₹{totals.subtotal}</span>
              </div>
              <div
                className="flex justify-between text-sm text-[#3E2723]"
                data-testid="cart-delivery"
              >
                <span>Delivery</span>
                <span>
                  {isFree ? (
                    <span
                      className="text-[#4A5D23] font-medium"
                      data-testid="cart-free-delivery"
                    >
                      Free
                    </span>
                  ) : (
                    `₹${delivery}`
                  )}
                </span>
              </div>
              {!isFree && threshold > 0 && (
                <div className="text-[11px] text-[#8B7355] tracking-wide">
                  Add ₹{threshold - totals.subtotal} more for free delivery
                </div>
              )}
              <div className="flex justify-between text-base text-[#3E2723] pt-2 border-t border-[#E8E2D9]">
                <span className="font-medium">Total</span>
                <span
                  className="font-semibold"
                  data-testid="cart-grand-total"
                >
                  ₹{grandTotal}
                </span>
              </div>
              <div className="text-[11px] text-[#8B7355] uppercase tracking-[0.2em] pt-1">
                Order sent via WhatsApp · we&rsquo;ll confirm on chat
              </div>
              <button
                onClick={() => setShowOrder(true)}
                data-testid="request-order-btn"
                className="w-full pill-btn"
              >
                Order on WhatsApp
              </button>
            </div>
          )}
        </SheetContent>
      </Sheet>

      <WhatsAppOrderDialog
        open={showOrder}
        onOpenChange={setShowOrder}
        settings={settings}
        delivery={delivery}
        grandTotal={grandTotal}
      />
    </>
  );
};

export default CartSidebar;
