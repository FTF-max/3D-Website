const Footer = () => {
  return (
    <footer
      data-testid="site-footer"
      className="mt-24 border-t border-[#E8E2D9] bg-[#F7F4F0]"
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-12 py-14 grid grid-cols-1 md:grid-cols-3 gap-10">
        <div>
          <div className="font-serif-display text-2xl text-[#3E2723]">
            From The Farmer<span style={{ color: "var(--terracotta)" }}>.</span>
          </div>
          <p className="mt-4 text-sm text-[#5D4037]/80 max-w-xs leading-relaxed">
            Everyday food, sourced directly from the farms that grew it.
            No middle layers. No fake promises.
          </p>
        </div>
        <div>
          <div className="label-eyebrow mb-3">The Promise</div>
          <ul className="text-sm text-[#3E2723] space-y-2">
            <li>Every batch has a farmer name.</li>
            <li>Every price is seasonal &amp; fair.</li>
            <li>Every harvest is traceable.</li>
          </ul>
        </div>
        <div>
          <div className="label-eyebrow mb-3">Reach Us</div>
          <ul className="text-sm text-[#3E2723] space-y-2">
            <li>hello@fromthefarmer.in</li>
            <li>+91 98000 00000</li>
            <li>Mon–Sat · 9am to 6pm IST</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-[#E8E2D9] py-5 text-center text-xs text-[#8B7355] tracking-wider uppercase">
        © {new Date().getFullYear()} From The Farmer · Know who grew it.
      </div>
    </footer>
  );
};

export default Footer;
