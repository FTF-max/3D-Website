import Hero3D from "@/components/Hero3D";
import ScrollZones from "@/components/ScrollZones";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { MEDIA } from "@/lib/media";

const Story = () => (
  <section
    id="story"
    data-testid="story-section"
    className="relative py-24 md:py-32 bg-[#F7F4F0]"
  >
    <div className="max-w-[1400px] mx-auto px-6 md:px-12 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
      <motion.div
        className="lg:col-span-5"
        initial={{ opacity: 0, x: -30 }}
        whileInView={{ opacity: 1, x: 0 }}
        viewport={{ once: true, amount: 0.3 }}
        transition={{ duration: 0.9 }}
      >
        <div className="label-eyebrow">Why we exist</div>
        <h2 className="font-serif-display text-[#3E2723] text-4xl md:text-5xl lg:text-6xl leading-[1] mt-6">
          Know who<br />grew it.
        </h2>
        <p className="mt-6 text-[#3E2723]/80 text-base md:text-lg max-w-[440px] leading-relaxed">
          Every pack you see here was harvested by a person we&rsquo;ve met, in a village
          we&rsquo;ve visited, from a batch we can trace. No relabelled commodity grains.
          No invisible middle layer.
        </p>
        <Link
          to="/shop"
          data-testid="story-cta"
          className="inline-block mt-10 sharp-btn"
        >
          Shop the harvest
        </Link>
      </motion.div>
      <motion.div
        className="lg:col-span-7 grid grid-cols-2 gap-4"
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.2 }}
        transition={{ duration: 0.9, delay: 0.1 }}
      >
        <img
          src={MEDIA.context.farmer}
          alt="Farmer"
          className="w-full aspect-[3/4] object-cover"
        />
        <div className="grid grid-rows-2 gap-4">
          <img
            src={MEDIA.context.harvest}
            alt="Harvest"
            className="w-full h-full object-cover"
          />
          <div className="bg-[#4A5D23] text-[#F7F4F0] p-8 flex flex-col justify-end">
            <div className="label-eyebrow" style={{ color: "#DDA77B" }}>
              The promise
            </div>
            <div className="font-serif-display text-2xl md:text-3xl mt-3 leading-tight">
              Everyday food you can trust.
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  </section>
);

const Principles = () => {
  const items = [
    { n: "01", t: "Single-batch sourcing", d: "Every product ships from one farmer, one harvest." },
    { n: "02", t: "No anonymous commodity", d: "You always see the village and the name." },
    { n: "03", t: "Seasonal, not evergreen", d: "Some months a rice runs out. That&rsquo;s the point." },
    { n: "04", t: "Fair, seasonal prices", d: "Paid upfront to farmers. No haggled margins." },
  ];
  return (
    <section className="py-24 md:py-28 bg-[#E8E2D9]" data-testid="principles-section">
      <div className="max-w-[1400px] mx-auto px-6 md:px-12">
        <div className="label-eyebrow">How we work</div>
        <h2 className="font-serif-display text-[#3E2723] text-3xl md:text-5xl mt-4 max-w-[640px]">
          Four things we won&rsquo;t bend on.
        </h2>
        <div className="mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10">
          {items.map((it) => (
            <motion.div
              key={it.n}
              data-testid={`principle-${it.n}`}
              className="border-t border-[#3E2723]/30 pt-5"
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6 }}
            >
              <div className="text-xs tracking-[0.3em] text-[#4A5D23] font-semibold">
                {it.n}
              </div>
              <div className="font-serif-display text-[#3E2723] text-2xl mt-3 leading-tight">
                {it.t}
              </div>
              <p className="mt-3 text-sm text-[#3E2723]/75 leading-relaxed">
                {it.d.replace("&rsquo;", "'")}
              </p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
};

const Home = () => {
  return (
    <div data-testid="home-page">
      <Hero3D />
      <ScrollZones />
      <Story />
      <Principles />
    </div>
  );
};

export default Home;
