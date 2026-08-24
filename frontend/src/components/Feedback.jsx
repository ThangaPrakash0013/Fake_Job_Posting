import { ScanSearch, AlertCircle } from "lucide-react";

export function EmptyState({ icon: Icon = ScanSearch, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-hairline bg-surface/60 px-6 py-16 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-black/[0.04] text-ink-muted">
        <Icon size={22} />
      </span>
      <h3 className="font-display font-semibold text-lg text-ink">{title}</h3>
      {description && <p className="max-w-sm text-sm text-ink-muted">{description}</p>}
      {action}
    </div>
  );
}

export function ErrorBanner({ message }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-3 rounded-lg border border-risk-critical/30 bg-risk-critical-bg px-4 py-3 text-sm text-risk-critical">
      <AlertCircle size={18} className="mt-0.5 shrink-0" />
      <span>{message}</span>
    </div>
  );
}
