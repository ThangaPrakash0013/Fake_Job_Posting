import { useState } from "react";
import { ScanSearch } from "lucide-react";
import ScanForm from "../components/ScanForm";
import ResultsPanel from "../components/ResultsPanel";
import LoadingScanner from "../components/LoadingScanner";
import { EmptyState, ErrorBanner } from "../components/Feedback";
import { analyzeJobPosting, analyzeJobUrl } from "../services/api";

export default function Analyze() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  async function runAnalysis(payloadOrFn) {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await payloadOrFn();
      setResult(data);
    } catch (e) {
      setError(e.message || "The analysis could not be completed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  const handleSubmit = (payload) => runAnalysis(() => analyzeJobPosting(payload));
  const handleSubmitUrl = (url) => runAnalysis(() => analyzeJobUrl(url));

  return (
    <div className="mx-auto max-w-6xl px-6 py-12">
      <div className="mb-8 max-w-2xl">
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-brand">Analyzer</p>
        <h1 className="mt-3 font-display text-3xl font-semibold text-ink">
          Scan a job posting
        </h1>
        <p className="mt-2 text-sm text-ink-muted">
          Paste the full text, fill in what you know, or link a public posting.
          Results are generated live by the trained model &mdash; nothing here is hardcoded.
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        <div className="rounded-xl border border-hairline bg-surface p-6">
          <ScanForm onSubmit={handleSubmit} onSubmitUrl={handleSubmitUrl} loading={loading} />
        </div>

        <div>
          {error && (
            <div className="mb-4">
              <ErrorBanner message={error} />
            </div>
          )}

          {loading && <LoadingScanner />}

          {!loading && !result && !error && (
            <EmptyState
              icon={ScanSearch}
              title="Your case file will appear here"
              description="Submit a job posting on the left to see the risk score, probability, and detected fraud signals."
            />
          )}

          {!loading && result && <ResultsPanel result={result} />}
        </div>
      </div>
    </div>
  );
}
