import RiskGauge, { RiskBadge } from "./RiskGauge";
import ReasonList from "./ReasonList";
import { Gauge, ShieldCheck } from "lucide-react";

export default function ResultsPanel({ result }) {
  if (!result) return null;

  const {
    prediction, risk_score, risk_level, fraud_probability, confidence,
    reasons, recommendation, model_name, model_version, created_at, disclaimer,
  } = result;

  return (
    <div className="space-y-6">
      <div className="flex flex-col items-center gap-5 rounded-xl border border-hairline bg-surface px-6 py-8 text-center sm:flex-row sm:text-left">
        <RiskGauge score={risk_score} level={risk_level} size={148} />
        <div className="flex-1">
          <RiskBadge level={risk_level} />
          <h3 className="mt-2 font-display text-2xl font-semibold text-ink">{prediction}</h3>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm sm:max-w-xs">
            <div>
              <dt className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Fraud probability
              </dt>
              <dd className="font-medium text-ink">{(fraud_probability * 100).toFixed(1)}%</dd>
            </div>
            <div>
              <dt className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Model confidence
              </dt>
              <dd className="font-medium text-ink">{(confidence * 100).toFixed(1)}%</dd>
            </div>
          </dl>
        </div>
      </div>

      <div className="rounded-xl border border-hairline bg-surface p-5">
        <div className="mb-3 flex items-center gap-2">
          <ShieldCheck size={16} className="text-ink-muted" />
          <h4 className="font-mono text-xs font-medium uppercase tracking-wider text-ink-muted">
            Recommendation
          </h4>
        </div>
        <p className="text-sm leading-relaxed text-ink">{recommendation}</p>
      </div>

      <div>
        <div className="mb-3 flex items-center gap-2">
          <Gauge size={16} className="text-ink-muted" />
          <h4 className="font-mono text-xs font-medium uppercase tracking-wider text-ink-muted">
            Case file &mdash; detected indicators
          </h4>
        </div>
        <ReasonList reasons={reasons} />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-hairline pt-4 font-mono text-[11px] text-ink-muted">
        <span>
          model {model_name} &middot; version {model_version}
          {created_at && <> &middot; {new Date(created_at).toLocaleString()}</>}
        </span>
      </div>
      {disclaimer && <p className="text-xs italic text-ink-muted">{disclaimer}</p>}
    </div>
  );
}
