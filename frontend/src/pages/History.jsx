import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { History as HistoryIcon, Trash2, ArrowUpRight } from "lucide-react";
import { listPredictions, deletePrediction } from "../services/api";
import { RiskBadge } from "../components/RiskGauge";
import { EmptyState, ErrorBanner } from "../components/Feedback";
import LoadingScanner from "../components/LoadingScanner";

export default function History() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  async function load() {
    setError(null);
    try {
      const data = await listPredictions({ limit: 100 });
      setItems(data);
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleDelete(id) {
    setDeletingId(id);
    try {
      await deletePrediction(id);
      setItems((prev) => prev.filter((p) => p.prediction_id !== id));
    } catch (e) {
      setError(e.message);
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-6 py-12">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-brand">Log</p>
          <h1 className="mt-3 font-display text-3xl font-semibold text-ink">Prediction history</h1>
          <p className="mt-2 text-sm text-ink-muted">Every posting scanned in this session, most recent first.</p>
        </div>
      </div>

      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

      {items === null && !error && <LoadingScanner label="Loading history..." />}

      {items && items.length === 0 && (
        <EmptyState
          icon={HistoryIcon}
          title="No postings scanned yet"
          description="Run your first scan and it will show up here."
          action={
            <Link to="/analyze" className="mt-2 text-sm font-medium text-brand hover:text-brand-dim">
              Scan a posting &rarr;
            </Link>
          }
        />
      )}

      {items && items.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-hairline bg-surface">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-hairline bg-black/[0.02] font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                <th className="px-4 py-3 font-medium">Date</th>
                <th className="px-4 py-3 font-medium">Title</th>
                <th className="px-4 py-3 font-medium">Company</th>
                <th className="px-4 py-3 font-medium">Score</th>
                <th className="px-4 py-3 font-medium">Prediction</th>
                <th className="px-4 py-3 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((p) => (
                <tr key={p.prediction_id} className="border-b border-hairline last:border-0 hover:bg-black/[0.015]">
                  <td className="px-4 py-3 font-mono text-xs text-ink-muted whitespace-nowrap">
                    {new Date(p.created_at).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}
                  </td>
                  <td className="max-w-[220px] truncate px-4 py-3 text-ink">{p.title || "(untitled posting)"}</td>
                  <td className="max-w-[160px] truncate px-4 py-3 text-ink-muted">{p.company || "\u2014"}</td>
                  <td className="px-4 py-3">
                    <RiskBadge level={p.risk_level} />
                  </td>
                  <td className="px-4 py-3 text-ink">{p.prediction}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-end gap-3">
                      <Link
                        to={`/history/${p.prediction_id}`}
                        className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:text-brand-dim"
                      >
                        View <ArrowUpRight size={12} />
                      </Link>
                      <button
                        onClick={() => handleDelete(p.prediction_id)}
                        disabled={deletingId === p.prediction_id}
                        className="text-ink-muted hover:text-risk-critical disabled:opacity-40"
                        aria-label="Delete prediction"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
