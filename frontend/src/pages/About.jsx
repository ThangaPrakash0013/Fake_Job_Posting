const MODEL_COMPARISON = [
  { model: "Linear SVM (selected)", accuracy: "98.52%", precision: "92.3%", recall: "71.3%", f1: "80.5%", prAuc: "0.892" },
  { model: "XGBoost", accuracy: "97.85%", precision: "78.4%", recall: "68.3%", f1: "73.0%", prAuc: "0.818" },
  { model: "Random Forest", accuracy: "97.38%", precision: "89.8%", recall: "43.6%", f1: "58.7%", prAuc: "0.759" },
  { model: "Logistic Regression", accuracy: "96.16%", precision: "52.9%", recall: "90.1%", f1: "66.7%", prAuc: "0.800" },
];

const RISK_BUCKETS = [
  { range: "0\u201329", label: "LOW", color: "var(--color-risk-low)", desc: "Legitimate" },
  { range: "30\u201359", label: "MEDIUM", color: "var(--color-risk-medium)", desc: "Suspicious" },
  { range: "60\u201379", label: "HIGH", color: "var(--color-risk-high)", desc: "Likely fraudulent" },
  { range: "80\u2013100", label: "CRITICAL", color: "var(--color-risk-critical)", desc: "Likely fraudulent" },
];

function Section({ eyebrow, title, children }) {
  return (
    <section className="border-b border-hairline py-12 first:pt-0 last:border-0">
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-brand">{eyebrow}</p>
      <h2 className="mt-2 font-display text-2xl font-semibold text-ink">{title}</h2>
      <div className="mt-5 space-y-4 text-sm leading-relaxed text-ink-muted">{children}</div>
    </section>
  );
}

export default function About() {
  return (
    <div className="mx-auto max-w-3xl px-6 py-12">
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-brand">Technical bulletin</p>
      <h1 className="mt-3 font-display text-3xl font-semibold text-ink">How Scanline works</h1>
      <p className="mt-3 text-sm text-ink-muted">
        A transparent look at the dataset, model, and scoring methodology behind every result.
      </p>

      <Section eyebrow="01 &middot; Dataset" title="EMSCAD employment scam archive">
        <p>
          The model is trained on the Employment Scam Archival Dataset (EMSCAD),
          17,880 real job postings labeled as legitimate or fraudulent. After
          removing exact and near-duplicate postings, 15,787 postings remained
          across a 70 / 15 / 15 train / validation / test split, stratified to
          preserve the class balance.
        </p>
        <p>
          The dataset is highly imbalanced: only about 4.8% of postings are
          fraudulent. That imbalance shapes every downstream decision &mdash;
          models are trained with class weighting, and selection prioritizes
          recall and precision-recall AUC over raw accuracy, since a model
          that simply predicts "legitimate" every time would already be
          95%+ "accurate" while catching zero fraud.
        </p>
      </Section>

      <Section eyebrow="02 &middot; NLP pipeline" title="TF-IDF text signal + 25 engineered indicators">
        <p>
          Every posting's title, company profile, description, requirements,
          and benefits are combined and vectorized with TF-IDF (unigrams and
          bigrams, 20,000-term vocabulary). Separately, 25 rule-based
          "signal" features are extracted directly from the raw text and
          structured fields &mdash; URL and email counts, capitalization
          ratio, urgency language, payment-request language, guaranteed-
          income phrasing, missing company profile/logo, and more.
        </p>
        <p>
          Both feature sets are combined into a single 20,025-dimension
          matrix per posting. The exact same feature-extraction code runs at
          training time and at request time, so there is no drift between
          how the model was trained and how it sees live traffic.
        </p>
      </Section>

      <Section eyebrow="03 &middot; Model selection" title="Four models compared, Linear SVM selected">
        <p>
          Logistic Regression, Linear SVM (Platt-scaled for probability
          output), Random Forest, and XGBoost were all trained on identical
          features and compared on a held-out validation split using a
          composite score: <code className="font-mono text-ink">0.40 &times; PR-AUC + 0.30 &times; Recall + 0.30 &times; F1</code>,
          weighted toward recall and PR-AUC because missing a fraudulent
          posting is costlier than over-flagging a legitimate one.
        </p>
        <div className="overflow-x-auto rounded-lg border border-hairline">
          <table className="w-full min-w-[480px] text-left text-xs">
            <thead className="bg-black/[0.03] font-mono uppercase tracking-wider text-ink-muted">
              <tr>
                <th className="px-3 py-2 font-medium">Model</th>
                <th className="px-3 py-2 font-medium">Accuracy</th>
                <th className="px-3 py-2 font-medium">Precision</th>
                <th className="px-3 py-2 font-medium">Recall</th>
                <th className="px-3 py-2 font-medium">F1</th>
                <th className="px-3 py-2 font-medium">PR-AUC</th>
              </tr>
            </thead>
            <tbody>
              {MODEL_COMPARISON.map((m) => (
                <tr key={m.model} className={`border-t border-hairline ${m.model.includes("selected") ? "bg-brand/5" : ""}`}>
                  <td className="px-3 py-2 font-medium text-ink">{m.model}</td>
                  <td className="px-3 py-2">{m.accuracy}</td>
                  <td className="px-3 py-2">{m.precision}</td>
                  <td className="px-3 py-2">{m.recall}</td>
                  <td className="px-3 py-2">{m.f1}</td>
                  <td className="px-3 py-2">{m.prAuc}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Figures shown above are on the <strong className="text-ink">validation</strong> split
          used for model selection. On the <strong className="text-ink">held-out test set</strong> (2,369
          postings, never used during training or selection), the selected
          Linear SVM reaches <strong className="text-ink">98.78% accuracy</strong> with{" "}
          <strong className="text-ink">84.2% recall</strong> and{" "}
          <strong className="text-ink">86.7% precision</strong> on the fraud class (F1 85.4%, PR-AUC
          0.891) &mdash; catching roughly 5 out of every 6 fraudulent postings while keeping false alarms low.
        </p>
      </Section>

      <Section eyebrow="04 &middot; Risk scoring" title="Not just probability &times; 100">
        <p>
          The final 0&ndash;100 score starts from the calibrated model
          probability, then applies two small, bounded adjustments: a{" "}
          <strong className="text-ink">critical-signal safety net</strong> (+8
          points per near-certain fraud indicator &mdash; payment requests,
          credential harvesting, guaranteed-income language &mdash; capped at
          +15) so a single unambiguous red flag can't be diluted by an
          otherwise bland posting, and a{" "}
          <strong className="text-ink">reassurance dampener</strong> (&minus;8
          points) when strong legitimacy indicators are all present.
        </p>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {RISK_BUCKETS.map((b) => (
            <div key={b.label} className="rounded-lg border border-hairline p-3 text-center">
              <div className="mx-auto mb-2 h-1.5 w-8 rounded-full" style={{ background: b.color }} />
              <p className="font-mono text-xs font-semibold" style={{ color: b.color }}>{b.label}</p>
              <p className="mt-0.5 text-[11px] text-ink-muted">{b.range}</p>
            </div>
          ))}
        </div>
      </Section>

      <Section eyebrow="05 &middot; Explainability" title="Every score comes with a case file">
        <p>
          Because the selected model is linear, each feature's exact
          contribution to a given prediction can be computed in closed form
          (the SHAP value for a linear model is <code className="font-mono text-ink">w<sub>i</sub> &times; (x<sub>i</sub> &minus; mean<sub>i</sub>)</code>).
          These contributions are combined with the rule-based signals into
          plain-language reasons, ranked by severity, so a result is never
          just a number.
        </p>
      </Section>

      <Section eyebrow="06 &middot; Limitations" title="What this tool can't do">
        <ul className="list-disc space-y-2 pl-5">
          <li>It is a statistical risk signal, not a verdict &mdash; both false positives and false negatives happen.</li>
          <li>Training data runs through the early 2010s; new scam patterns may not be represented.</li>
          <li>It cannot verify a company's real-world identity or check registries/licensing.</li>
          <li>URL analysis only reads publicly accessible pages and does not bypass logins or paywalls.</li>
        </ul>
      </Section>

      <Section eyebrow="07 &middot; Stack" title="Technologies used">
        <p>
          <strong className="text-ink">ML:</strong> Python, scikit-learn, XGBoost, NumPy, pandas &middot;{" "}
          <strong className="text-ink">Backend:</strong> FastAPI, Pydantic, SQLAlchemy, PostgreSQL &middot;{" "}
          <strong className="text-ink">Frontend:</strong> React, Vite, Tailwind CSS &middot;{" "}
          <strong className="text-ink">Deployment:</strong> Docker Compose
        </p>
      </Section>
    </div>
  );
}
