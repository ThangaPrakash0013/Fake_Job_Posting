import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { getPrediction } from "../services/api";
import ResultsPanel from "../components/ResultsPanel";
import LoadingScanner from "../components/LoadingScanner";
import { ErrorBanner } from "../components/Feedback";

export default function HistoryDetail() {
  const { id } = useParams();
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setDetail(null);
    setError(null);
    getPrediction(id)
      .then(setDetail)
      .catch((e) => setError(e.status === 404 ? "This prediction no longer exists." : e.message));
  }, [id]);

  return (
    <div className="mx-auto max-w-3xl px-6 py-12">
      <Link to="/history" className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-muted hover:text-ink">
        <ArrowLeft size={14} /> Back to history
      </Link>

      {error && <div className="mt-6"><ErrorBanner message={error} /></div>}
      {!detail && !error && <LoadingScanner label="Loading case file..." />}

      {detail && (
        <div className="mt-6">
          <div className="mb-6">
            <h1 className="font-display text-2xl font-semibold text-ink">
              {detail.title || "(untitled posting)"}
            </h1>
            {detail.company && <p className="text-sm text-ink-muted">{detail.company}</p>}
          </div>
          <ResultsPanel result={detail} />
          {detail.description && (
            <div className="mt-8 rounded-xl border border-hairline bg-surface p-5">
              <h4 className="mb-2 font-mono text-xs font-medium uppercase tracking-wider text-ink-muted">
                Original description
              </h4>
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-ink-muted">
                {detail.description}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
