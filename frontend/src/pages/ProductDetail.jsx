import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { fetchProduct } from "@/lib/api";
import { useCart } from "@/context/CartContext";
import { ArrowLeft, Minus, Plus } from "lucide-react";
import { MEDIA } from "@/lib/media";
import { motion } from "framer-motion";
import { toast } from "sonner";

const ProductDetail = () => {
  const { slug } = useParams();
  const [product, setProduct] = useState(null);
  const [qty, setQty] = useState(1);
  const [error, setError] = useState(false);
  const { addItem } = useCart();

  useEffect(() => {
    setError(false);
    fetchProduct(slug).then(setProduct).catch(() => setError(true));
  }, [slug]);

  if (error) {
    return (
      <div className="pt-32 min-h-[70vh] text-center" data-testid="product-not-found">
        <div className="font-serif-display text-3xl text-[#3E2723]">Not found.</div>
        <Link to="/shop" className="mt-4 inline-block sharp-btn">Back to shop</Link>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="pt-32 min-h-[70vh] text-center text-[#8B7355] text-xs tracking-widest uppercase">
        Loading…
      </div>
    );
  }

  const outOfStock = (product.stock_qty ?? 0) <= 0 || product.is_active === false;

  const onAdd = () => {
    if (outOfStock) return;
    addItem(product, qty);
    toast.success(`${qty} × ${product.name} added`);
  };

  return (
    <div data-testid="product-detail-page" className="pt-20 md:pt-24 bg-[#F7F4F0]">
      <div className="max-w-[1400px] mx-auto px-6 md:px-12 py-10">
        <Link
          to="/shop"
          data-testid="back-to-shop"
          className="inline-flex items-center gap-2 text-xs tracking-[0.2em] uppercase text-[#3E2723] hover:text-[#4A5D23]"
        >
          <ArrowLeft className="w-4 h-4" /> Back to shop
        </Link>

        <div className="mt-8 grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-16">
          <motion.div
            className="lg:col-span-7"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.6 }}
          >
            <div className="relative aspect-[4/5] lg:aspect-[4/4] overflow-hidden bg-[#E8E2D9]">
              <img
                src={product.image_url}
                alt={product.name}
                className="w-full h-full object-cover"
              />
              <span
                className="absolute top-5 left-5 label-eyebrow px-3 py-1.5 bg-[#F7F4F0]/90 backdrop-blur"
                style={{ color: "var(--moss)" }}
              >
                {product.category} · {product.availability}
              </span>
            </div>
          </motion.div>

          <motion.div
            className="lg:col-span-5"
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: 0.1 }}
          >
            <div className="label-eyebrow">Batch {product.batch_id}</div>
            <h1 className="font-serif-display text-[#3E2723] text-4xl md:text-5xl lg:text-6xl leading-[1] mt-4">
              {product.name}
            </h1>

            <div className="mt-5 flex items-end gap-3">
              <div className="text-3xl font-medium text-[#3E2723]">₹{product.price}</div>
              <div className="text-xs uppercase tracking-[0.2em] text-[#8B7355] pb-1">
                / {product.unit}
              </div>
            </div>

            <p className="mt-8 text-[#3E2723]/85 leading-relaxed">
              {product.description}
            </p>
            <p className="mt-4 text-[#3E2723] font-medium">
              {product.differentiator}
            </p>

            <div className="mt-10 grid grid-cols-2 gap-5 border-t border-[#E8E2D9] pt-6">
              <div>
                <div className="label-eyebrow">Farmer</div>
                <div className="font-serif-display text-2xl text-[#3E2723] mt-1">
                  {product.farmer_name}
                </div>
              </div>
              <div>
                <div className="label-eyebrow">Village</div>
                <div className="text-[#3E2723] mt-2 text-sm">{product.village}</div>
              </div>
              <div>
                <div className="label-eyebrow">Harvest</div>
                <div className="text-[#3E2723] mt-2 text-sm">{product.harvest}</div>
              </div>
              <div>
                <div className="label-eyebrow">State</div>
                <div className="text-[#3E2723] mt-2 text-sm">{product.state}</div>
              </div>
            </div>

            <div className="mt-10 flex items-center gap-4">
              <div className="inline-flex items-center border border-[#3E2723] rounded-full">
                <button
                  onClick={() => setQty(Math.max(1, qty - 1))}
                  data-testid="qty-dec"
                  className="w-10 h-10 flex items-center justify-center text-[#3E2723] hover:bg-[#E8E2D9]/50 rounded-l-full"
                >
                  <Minus className="w-4 h-4" />
                </button>
                <span className="w-10 text-center text-sm">{qty}</span>
                <button
                  onClick={() => setQty(qty + 1)}
                  data-testid="qty-inc"
                  className="w-10 h-10 flex items-center justify-center text-[#3E2723] hover:bg-[#E8E2D9]/50 rounded-r-full"
                >
                  <Plus className="w-4 h-4" />
                </button>
              </div>
              <button
                onClick={onAdd}
                disabled={outOfStock}
                data-testid="detail-add-to-cart"
                className="flex-1 pill-btn disabled:bg-[#A69B8D] disabled:cursor-not-allowed"
              >
                {outOfStock
                  ? "Out of stock"
                  : `Add to basket · ₹${product.price * qty}`}
              </button>
            </div>

            <div className="mt-10 flex items-center gap-4 border-t border-[#E8E2D9] pt-6">
              <img
                src={MEDIA.context.farmer}
                alt="Farm context"
                className="w-16 h-16 object-cover border border-[#E8E2D9]"
              />
              <div className="text-xs text-[#5D4037]/80 leading-relaxed max-w-[320px]">
                Packed at source within 72 hours of harvest. Shipped cold-chain free —
                Indian kitchens have stored grain this way for generations.
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default ProductDetail;
