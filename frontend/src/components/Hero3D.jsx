import { motion, useScroll, useTransform } from "framer-motion";
import { useMemo, useRef } from "react";
import { ArrowDown } from "lucide-react";
import { MEDIA } from "@/lib/media";

// Pure-CSS golden dust particles (no R3F — avoids visual-edits conflict, faster)
const Dust = () => {
  const dots = useMemo(
    () =>
      Array.from({ length: 60 }).map((_, i) => ({
        id: i,
        left: Math.random() * 100,
        top: Math.random() * 100,
        size: 1 + Math.random() * 3,
        delay: Math.random() * 8,
        duration: 12 + Math.random() * 14,
        drift: (Math.random() - 0.5) * 80,
        opacity: 0.25 + Math.random() * 0.55,
      })),
    []
  );
  return (
    <div className="absolute inset-0 pointer-events-none overflow-hidden">
      {dots.map((d) => (
        <span
          key={d.id}
          className="absolute rounded-full"
          style={{
            left: `${d.left}%`,
            top: `${d.top}%`,
            width: `${d.size}px`,
            height: `${d.size}px`,
            background: "#F4D7A1",
            opacity: d.opacity,
            boxShadow: "0 0 6px rgba(244, 215, 161, 0.8)",
            animation: `dust-float ${d.duration}s ease-in-out ${d.delay}s infinite`,
            ["--drift"]: `${d.drift}px`,
          }}
        />
      ))}
      <style>{`
        @keyframes dust-float {
          0%   { transform: translate(0, 0); }
          50%  { transform: translate(var(--drift), -60px); }
          100% { transform: translate(0, 0); }
        }
      `}</style>
    </div>
  );
};

const Hero3D = () => {
  const ref = useRef(null);
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start start", "end start"],
  });
  // Parallax + slow zoom to emulate "walking into the field"
  const scale = useTransform(scrollYProgress, [0, 1], [1.08, 1.22]);
  const y = useTransform(scrollYProgress, [0, 1], ["0%", "25%"]);
  const textY = useTransform(scrollYProgress, [0, 1], ["0%", "-30%"]);
  const fade = useTransform(scrollYProgress, [0, 0.8], [1, 0]);

  return (
    <section
      ref={ref}
      data-testid="hero-3d"
      className="relative h-[100vh] w-full overflow-hidden"
      style={{ background: "#1F1A14" }}
    >
      <motion.div
        className="absolute inset-0 bg-cover bg-center will-change-transform"
        style={{
          backgroundImage: `url(${MEDIA.hero})`,
          scale,
          y,
        }}
      />
      {/* Warm golden-hour grade */}
      <div
        className="absolute inset-0"
        style={{
          background:
            "linear-gradient(180deg, rgba(31,26,20,0.15) 0%, rgba(31,26,20,0.35) 50%, rgba(31,26,20,0.75) 100%)",
        }}
      />
      <div
        className="absolute inset-0"
        style={{
          background:
            "radial-gradient(ellipse at 50% 55%, rgba(221,167,123,0.18) 0%, transparent 60%)",
          mixBlendMode: "screen",
        }}
      />
      <Dust />

      <motion.div
        style={{ y: textY, opacity: fade }}
        className="relative z-10 h-full flex flex-col justify-end pb-24 md:pb-32 px-6 md:px-12 lg:px-24 max-w-[1400px] mx-auto"
      >
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 1.2, ease: [0.22, 1, 0.36, 1] }}
        >
          <div
            className="label-eyebrow"
            style={{ color: "#DDA77B" }}
            data-testid="hero-eyebrow"
          >
            Sona Masoori · Harvest No. 11 · 2025
          </div>
          <h1
            data-testid="hero-title"
            className="font-serif-display text-[#F7F4F0] text-5xl md:text-7xl lg:text-[96px] leading-[0.95] mt-6 max-w-[900px]"
          >
            You&rsquo;ve just walked<br />into the field.
          </h1>
          <p
            data-testid="hero-sub"
            className="mt-8 max-w-[520px] text-[#F7F4F0]/80 text-base md:text-lg leading-relaxed"
          >
            Step through the zones below &mdash; paddy, pulses, spice floor, jaggery pan,
            forest honey. Meet the farmer behind every batch. Then pick what you want,
            and we&rsquo;ll pack it at source.
          </p>
          <div className="mt-10 flex items-center gap-3 text-[#F7F4F0]/90">
            <ArrowDown className="w-4 h-4 animate-bounce" />
            <span className="text-xs tracking-[0.3em] uppercase">
              Scroll through the farm
            </span>
          </div>
        </motion.div>
      </motion.div>
    </section>
  );
};

export default Hero3D;
