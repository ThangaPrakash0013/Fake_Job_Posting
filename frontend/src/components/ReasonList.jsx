import { AlertTriangle, ShieldAlert, Info, CheckCircle2 } from "lucide-react";

const SEVERITY_STYLES = {
  critical: {
    icon: ShieldAlert,
    color: "var(--color-risk-critical)",
    bg: "var(--color-risk-critical-bg)",
    label: "Critical",
  },
  warning: {
    icon: AlertTriangle,
    color: "var(--color-risk-high)",
    bg: "var(--color-risk-high-bg)",
    label: "Warning",
  },
  info: {
    icon: Info,
    color: "var(--color-ink-muted)",
    bg: "#eef0ee",
    label: "Note",
  },
  positive: {
    icon: CheckCircle2,
    color: "var(--color-risk-low)",
    bg: "var(--color-risk-low-bg)",
    label: "Checks out",
  },
};

/**
 * Renders the AI's explanation as a "case file" of tagged evidence rows —
 * each reason carries a severity marker and an optional category tag,
 * mirroring backend/app/ml/explainability.py's ExplanationReason shape.
 */
export default function ReasonList({ reasons = [] }) {
  if (!reasons.length) {
    return (
      <p className="text-sm text-ink-muted font-mono">
        No specific indicators were recorded for this posting.
      </p>
    );
  }

  return (
    <ul className="space-y-2">
      {reasons.map((r, i) => {
        const style = SEVERITY_STYLES[r.severity] || SEVERITY_STYLES.info;
        const Icon = style.icon;
        return (
          <li
            key={i}
            className="flex items-start gap-3 rounded-lg border border-hairline bg-surface px-4 py-3"
          >
            <span
              className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md"
              style={{ background: style.bg, color: style.color }}
            >
              <Icon size={14} strokeWidth={2.25} />
            </span>
            <div className="min-w-0">
              <p className="text-sm text-ink leading-snug">{r.reason}</p>
              {r.category && (
                <span className="mt-1 inline-block font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                  {r.category}
                </span>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
