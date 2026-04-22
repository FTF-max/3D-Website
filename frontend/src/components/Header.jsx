import { Link, useLocation } from "react-router-dom";
import { ShoppingBag, Menu } from "lucide-react";
import { useCart } from "@/context/CartContext";
import CartSidebar from "@/components/CartSidebar";
import { useEffect, useState } from "react";

const Header = () => {
  const { totals, setIsOpen } = useCart();
  const location = useLocation();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const onHome = location.pathname === "/";
  const bg = scrolled || !onHome
    ? "bg-[#F7F4F0]/92 backdrop-blur-lg border-b border-[#E8E2D9]"
    : "bg-transparent";

  const linkColor = scrolled || !onHome ? "text-[#3E2723]" : "text-[#F7F4F0]";

  return (
    <>
      <header
        data-testid="site-header"
        className={`fixed top-0 left-0 right-0 z-50 transition-all duration-500 ${bg}`}
      >
        <div className="max-w-[1400px] mx-auto px-6 md:px-12 flex items-center justify-between h-16 md:h-20">
          <Link
            to="/"
            data-testid="brand-logo"
            className={`font-serif-display text-2xl md:text-[28px] tracking-tight ${linkColor}`}
          >
            From The Farmer<span style={{ color: "var(--terracotta)" }}>.</span>
          </Link>

          <nav className="hidden md:flex items-center gap-10">
            <Link
              to="/"
              data-testid="nav-home"
              className={`text-sm tracking-wide uppercase hover:opacity-70 transition ${linkColor}`}
            >
              The Farm
            </Link>
            <Link
              to="/shop"
              data-testid="nav-shop"
              className={`text-sm tracking-wide uppercase hover:opacity-70 transition ${linkColor}`}
            >
              Shop
            </Link>
            <a
              href="/#story"
              data-testid="nav-story"
              className={`text-sm tracking-wide uppercase hover:opacity-70 transition ${linkColor}`}
            >
              Our Story
            </a>
          </nav>

          <button
            onClick={() => setIsOpen(true)}
            data-testid="open-cart-btn"
            className={`relative flex items-center gap-2 px-3 py-2 rounded-full border transition
              ${scrolled || !onHome ? "border-[#3E2723] text-[#3E2723] hover:bg-[#3E2723] hover:text-[#F7F4F0]" : "border-[#F7F4F0] text-[#F7F4F0] hover:bg-[#F7F4F0] hover:text-[#3E2723]"}`}
            aria-label="Open cart"
          >
            <ShoppingBag className="w-4 h-4" />
            <span className="text-xs font-medium tracking-wide">
              Cart ({totals.count})
            </span>
          </button>
        </div>
      </header>
      <CartSidebar />
    </>
  );
};

export default Header;
