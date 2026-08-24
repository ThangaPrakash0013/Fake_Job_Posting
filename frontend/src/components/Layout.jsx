import { useState } from "react";
import { NavLink, Link, useLocation } from "react-router-dom";
import { ScanSearch, Menu, X } from "lucide-react";

const navItems = [
  { to: "/", label: "Home", end: true },
  { to: "/analyze", label: "Analyze" },
  { to: "/history", label: "History" },
  { to: "/about", label: "About" },
];

function MobileMenu() {
  const [open, setOpen] = useState(false);
  const location = useLocation();

  return (
    <div className="md:hidden">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-label={open ? "Close menu" : "Open menu"}
        className="flex h-9 w-9 items-center justify-center rounded-md text-ink-muted hover:bg-black/[0.04]"
      >
        {open ? <X size={20} /> : <Menu size={20} />}
      </button>

      {open && (
        <div className="absolute inset-x-0 top-full border-b border-hairline bg-surface px-6 py-3 shadow-sm">
          <nav className="flex flex-col gap-1">
            {navItems.map((item) => {
              const isActive = item.end
                ? location.pathname === item.to
                : location.pathname.startsWith(item.to);
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setOpen(false)}
                  className={`rounded-md px-3 py-2.5 text-sm font-medium ${
                    isActive ? "bg-ink text-white" : "text-ink-muted hover:bg-black/[0.04] hover:text-ink"
                  }`}
                >
                  {item.label}
                </NavLink>
              );
            })}
          </nav>
        </div>
      )}
    </div>
  );
}

export default function Layout({ children }) {
  return (
    <div className="min-h-screen flex flex-col bg-paper text-ink font-body">
      <div className="bg-instrument text-white/80 font-mono text-[11px] tracking-wide uppercase text-center py-1.5 px-4">
        AI risk assessment tool &middot; not a guaranteed determination of fraud &middot; always use your own judgement
      </div>

      <header className="relative border-b border-hairline bg-surface/90 backdrop-blur sticky top-0 z-40">
        <div className="max-w-6xl mx-auto flex items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-2 group">
            <span className="flex h-8 w-8 items-center justify-center rounded-md bg-instrument text-white">
              <ScanSearch size={18} strokeWidth={2.25} />
            </span>
            <span className="font-display font-semibold text-lg tracking-tight">
              Scanline
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-ink text-white"
                      : "text-ink-muted hover:text-ink hover:bg-black/[0.04]"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <Link
              to="/analyze"
              className="hidden rounded-md bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand-dim transition-colors sm:inline-block"
            >
              Scan a posting
            </Link>
            <MobileMenu />
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-hairline bg-surface">
        <div className="max-w-6xl mx-auto px-6 py-10 grid gap-8 md:grid-cols-3 text-sm">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <ScanSearch size={16} className="text-ink-muted" />
              <span className="font-display font-semibold">Scanline</span>
            </div>
            <p className="text-ink-muted leading-relaxed max-w-xs">
              A real-time job posting fraud detector built on NLP and machine
              learning, trained on the EMSCAD employment scam archive.
            </p>
          </div>
          <div>
            <div className="font-mono text-xs uppercase tracking-wider text-ink-muted mb-3">
              Product
            </div>
            <ul className="space-y-2">
              <li><Link to="/analyze" className="hover:text-brand">Analyze a posting</Link></li>
              <li><Link to="/history" className="hover:text-brand">Prediction history</Link></li>
              <li><Link to="/about" className="hover:text-brand">How the model works</Link></li>
            </ul>
          </div>
          <div>
            <div className="font-mono text-xs uppercase tracking-wider text-ink-muted mb-3">
              Disclaimer
            </div>
            <p className="text-ink-muted leading-relaxed">
              This tool provides an automated risk signal, not legal or
              professional advice. If a posting requests money, banking
              details, or identity documents, treat it with extreme caution
              regardless of its score.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
