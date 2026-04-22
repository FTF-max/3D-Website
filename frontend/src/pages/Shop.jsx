import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import ProductCard from "@/components/ProductCard";
import { fetchProducts } from "@/lib/api";
import { motion } from "framer-motion";

const ZONES = [
  { id: "all", label: "All" },
  { id: "rice", label: "Rice" },
  { id: "pulses", label: "Pulses" },
  { id: "spices", label: "Spices" },
  { id: "jaggery", label: "Jaggery" },
  { id: "honey", label: "Honey" },
];

const Shop = () => {
  const [all, setAll] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchParams, setSearchParams] = useSearchParams();
  const active = searchParams.get("zone") || "all";

  useEffect(() => {
    fetchProducts()
      .then(setAll)
      .finally(() => setLoading(false));
  }, []);

  const list = useMemo(
    () => (active === "all" ? all : all.filter((p) => p.zone === active)),
    [all, active]
  );

  const setActive = (id) => {
    if (id === "all") setSearchParams({});
    else setSearchParams({ zone: id });
  };

  return (
    <div data-testid="shop-page" className="pt-28 md:pt-36 pb-20 bg-[#F7F4F0] min-h-screen">
      <div className="max-w-[1400px] mx-auto px-6 md:px-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
        >
          <div className="label-eyebrow">The harvest</div>
          <h1 className="font-serif-display text-[#3E2723] text-4xl md:text-6xl lg:text-7xl leading-[1] mt-4">
            Everything from<br />the farm.
          </h1>
          <p className="mt-6 text-[#3E2723]/80 max-w-[540px]">
            Eleven products. Each from a single farmer, a single batch. Prices are seasonal.
          </p>
        </motion.div>

        <div
          className="mt-12 flex flex-wrap gap-2 border-b border-[#E8E2D9] pb-4"
          data-testid="shop-filters"
        >
          {ZONES.map((z) => (
            <button
              key={z.id}
              onClick={() => setActive(z.id)}
              data-testid={`filter-${z.id}`}
              className={`px-5 py-2 rounded-full text-xs uppercase tracking-[0.2em] transition
                ${active === z.id
                  ? "bg-[#3E2723] text-[#F7F4F0]"
                  : "bg-transparent text-[#3E2723] border border-[#E8E2D9] hover:bg-[#E8E2D9]/60"}`}
            >
              {z.label}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="py-20 text-center text-[#8B7355] tracking-widest uppercase text-xs">
            Walking to the farm…
          </div>
        ) : list.length === 0 ? (
          <div className="py-20 text-center text-[#8B7355]">No products in this zone right now.</div>
        ) : (
          <div className="mt-10 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
            {list.map((p, i) => (
              <motion.div
                key={p.id}
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: i * 0.05 }}
              >
                <ProductCard product={p} />
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default Shop;
