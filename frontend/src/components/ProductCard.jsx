import { Link } from "react-router-dom";
import { Plus } from "lucide-react";
import { useCart } from "@/context/CartContext";
import { toast } from "sonner";

const ProductCard = ({ product, variant = "solid" }) => {
  const { addItem } = useCart();

  const isGlass = variant === "glass";

  const baseClass = isGlass
    ? "bg-[#F7F4F0]/92 backdrop-blur-xl border border-white/40"
    : "bg-[#F7F4F0] border border-[#E8E2D9]";

  const onAdd = (e) => {
    e.preventDefault();
    e.stopPropagation();
    addItem(product, 1);
    toast.success(`${product.name} added`, {
      description: `₹${product.price} · ${product.unit}`,
    });
  };

  return (
    <Link
      to={`/product/${product.slug}`}
      data-testid={`product-card-${product.slug}`}
      className={`product-card ${baseClass} group relative block overflow-hidden`}
    >
      <div className="relative aspect-[4/3] overflow-hidden bg-[#E8E2D9]">
        <img
          src={product.image_url}
          alt={product.name}
          loading="lazy"
          className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
        />
        <span
          className="absolute top-3 left-3 label-eyebrow px-2 py-1 bg-[#F7F4F0]/90 backdrop-blur text-[10px]"
          style={{ color: "var(--moss)" }}
        >
          {product.category}
        </span>
      </div>

      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h3 className="font-serif-display text-[#3E2723] text-2xl leading-tight">
              {product.name}
            </h3>
            <div className="mt-1 text-xs text-[#8B7355] tracking-wide">
              {product.farmer_name}
              <span className="divider-dot" />
              {product.village}
            </div>
          </div>
          <div className="text-right shrink-0">
            <div className="text-[#3E2723] font-medium">₹{product.price}</div>
            <div className="text-[11px] uppercase tracking-wider text-[#8B7355]">
              {product.unit}
            </div>
          </div>
        </div>

        <p className="mt-3 text-sm text-[#3E2723]/75 line-clamp-2 leading-relaxed">
          {product.differentiator}
        </p>

        <div className="mt-5 flex items-center justify-between">
          <span className="text-[11px] tracking-[0.2em] uppercase text-[#4A5D23] font-semibold">
            Batch {product.batch_id}
          </span>
          <button
            onClick={onAdd}
            data-testid={`add-to-cart-btn-${product.slug}`}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#3E2723] text-[#F7F4F0] text-xs tracking-wider uppercase hover:bg-[#4A5D23] transition"
          >
            <Plus className="w-3.5 h-3.5" /> Add
          </button>
        </div>
      </div>
    </Link>
  );
};

export default ProductCard;
