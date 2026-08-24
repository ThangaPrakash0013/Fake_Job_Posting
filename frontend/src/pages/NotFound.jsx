import { Link } from "react-router-dom";
import { CompassIcon } from "lucide-react";

export default function NotFound() {
  return (
    <div className="mx-auto flex max-w-xl flex-col items-center px-6 py-24 text-center">
      <span className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-black/[0.04] text-ink-muted">
        <CompassIcon size={22} />
      </span>
      <p className="font-mono text-xs uppercase tracking-wider text-ink-muted">404</p>
      <h1 className="mt-2 font-display text-2xl font-semibold text-ink">Page not found</h1>
      <p className="mt-2 text-sm text-ink-muted">
        The page you're looking for doesn't exist.
      </p>
      <Link to="/" className="mt-6 text-sm font-medium text-brand hover:text-brand-dim">
        Back to home
      </Link>
    </div>
  );
}
