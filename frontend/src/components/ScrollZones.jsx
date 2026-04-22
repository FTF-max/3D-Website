import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { ZONE_LIST } from "@/lib/media";
import { fetchProducts } from "@/lib/api";
import ProductCard from "@/components/ProductCard";

const ZoneBlock = ({ zone, products }) => {
  return (
    <section
      data-testid={`zone-${zone.id}`}
      className="relative min-h-[100vh] w-full flex items-center overflow-hidden grain-overlay"
    >
      <div
        className="absolute inset-0 bg-cover bg-center zone-fade"
        style={{
          backgroundImage: `linear-gradient(180deg, rgba(31,26,20,0.15) 0%, rgba(31,26,20,0.38) 100%), url(${zone.bg})`,
        }}
      />
      <div className="relative z-10 w-full max-w-[1400px] mx-auto px-6 md:px-12 py-24 md:py-32 grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
        <motion.div
          className="lg:col-span-4"
          initial={{ opacity: 0, x: -40 }}
          whileInView={{ opacity: 1, x: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
        >
          <div className="label-eyebrow" style={{ color: "#DDA77B" }}>
            {zone.eyebrow}
          </div>
          <h2
            className="font-serif-display text-[#F7F4F0] text-5xl md:text-6xl lg:text-7xl mt-5 leading-[0.95]"
            data-testid={`zone-title-${zone.id}`}
          >
            {zone.label}.
          </h2>
          <p className="mt-6 text-[#F7F4F0]/80 text-base md:text-lg max-w-[360px] leading-relaxed">
            {zone.tagline}
          </p>
          <Link
            to={`/shop?zone=${zone.id}`}
            data-testid={`zone-cta-${zone.id}`}
            className="inline-flex items-center gap-3 mt-10 text-[#F7F4F0] border-b border-[#DDA77B] pb-1 hover:text-[#DDA77B] transition text-sm tracking-[0.2em] uppercase"
          >
            See all {zone.label} <ArrowRight className="w-4 h-4" />
          </Link>
        </motion.div>

        <motion.div
          className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 gap-5"
          initial={{ opacity: 0, y: 50 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.2 }}
          transition={{ duration: 0.9, delay: 0.1 }}
        >
          {products.slice(0, 2).map((p) => (
            <ProductCard key={p.id} product={p} variant="glass" />
          ))}
        </motion.div>
      </div>
    </section>
  );
};

const ScrollZones = () => {
  const [byZone, setByZone] = useState({});

  useEffect(() => {
    fetchProducts().then((items) => {
      const grouped = items.reduce((acc, p) => {
        acc[p.zone] = acc[p.zone] || [];
        acc[p.zone].push(p);
        return acc;
      }, {});
      setByZone(grouped);
    });
  }, []);

  return (
    <div data-testid="scroll-zones">
      {ZONE_LIST.map((z) => (
        <ZoneBlock key={z.id} zone={z} products={byZone[z.id] || []} />
      ))}
    </div>
  );
};

export default ScrollZones;
