import { Link } from "react-router-dom";
import { ArrowRight, ShieldAlert, Wallet, UserX, ClipboardPaste, Cpu, Gauge as GaugeIcon, ListChecks } from "lucide-react";
import RiskGauge from "../components/RiskGauge";

const DEMO_REASONS = [
  "Guaranteed-income language",
  "Missing company profile",
  "Requests upfront payment",
];

const DANGER_FACTS = [
  {
    icon: Wallet,
    stat: "$50 avg.",
    title: "\u201cRegistration fees\u201d",
    body: "Fraudulent postings often ask applicants to pay for a starter kit, background check, or training before any job exists.",
  },
  {
    icon: UserX,
    stat: "1 in 20",
    title: "Postings in our training data",
    body: "Roughly 4.8% of the 15,787 real postings we analyzed from the EMSCAD employment scam archive were fraudulent.",
  },
  {
    icon: ShieldAlert,
    stat: "8x lift",
    title: "Guaranteed-income claims",
    body: "Postings using \u201cguaranteed income\u201d or \u201cget rich quick\u201d phrasing were roughly 8x more likely to be fraudulent in our data.",
  },
];

const STEPS = [
  {
    ref: "CASE\u201101",
    icon: ClipboardPaste,
    title: "Paste or link a posting",
    body: "Drop in the full text of a job ad, fill in structured fields, or hand us a public URL.",
  },
  {
    ref: "CASE\u201102",
    icon: Cpu,
    title: "NLP + ML pipeline runs",
    body: "TF-IDF text analysis and 25 engineered fraud-signal features feed a calibrated Linear SVM trained on real scam postings.",
  },
  {
    ref: "CASE\u201103",
    icon: GaugeIcon,
    title: "Risk score is computed",
    body: "The model's probability is combined with rule-based safety nets into a documented 0\u2013100 score.",
  },
  {
    ref: "CASE\u201104",
    icon: ListChecks,
    title: "You get a case file",
    body: "A plain-language breakdown of exactly which signals were detected \u2014 and a clear recommendation.",
  },
];

export default function Home() {
  return (
    <div>
      {/* HERO — dark instrument band */}
      <section className="scanlines bg-instrument text-white">
        <div className="mx-auto grid max-w-6xl gap-10 px-6 py-20 sm:py-24 md:grid-cols-2 md:items-center">
          <div>
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-white/50">
              Real-time fraud detection
            </p>
            <h1 className="mt-4 font-display text-4xl font-semibold leading-[1.08] tracking-tight sm:text-5xl">
              Read between the lines of every job posting.
            </h1>
            <p className="mt-5 max-w-md text-white/70 leading-relaxed">
              Paste a job ad and Scanline runs it through an NLP + machine
              learning pipeline trained on thousands of real employment
              scams &mdash; returning a risk score and the exact reasons
              behind it, in under two seconds.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link
                to="/analyze"
                className="inline-flex items-center gap-2 rounded-lg bg-brand px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-brand-dim"
              >
                Scan a job posting <ArrowRight size={16} />
              </Link>
              <a href="#how-it-works" className="text-sm font-medium text-white/70 hover:text-white">
                See how it works
              </a>
            </div>
          </div>

          <div className="flex justify-center md:justify-end">
            <div className="relative rounded-2xl border border-instrument-line bg-white/[0.03] p-6 backdrop-blur-sm">
              <div className="flex justify-center">
                <RiskGauge score={92} level="CRITICAL" size={160} />
              </div>
              <p className="mt-2 text-center font-mono text-[11px] uppercase tracking-wider text-white/50">
                Example scan result
              </p>
              <ul className="mt-4 space-y-1.5">
                {DEMO_REASONS.map((r) => (
                  <li key={r} className="flex items-center gap-2 text-xs text-white/70">
                    <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-risk-critical" />
                    {r}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* WHY IT MATTERS */}
      <section className="mx-auto max-w-6xl px-6 py-16">
        <div className="mb-10 max-w-2xl">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-brand">Why it matters</p>
          <h2 className="mt-3 font-display text-3xl font-semibold text-ink">
            Fake job postings aren&rsquo;t rare, and they&rsquo;re getting harder to spot.
          </h2>
        </div>
        <div className="grid gap-5 sm:grid-cols-3">
          {DANGER_FACTS.map((f) => (
            <div key={f.title} className="rounded-xl border border-hairline bg-surface p-6">
              <f.icon size={20} className="text-brand" />
              <p className="mt-4 font-display text-2xl font-semibold text-ink">{f.stat}</p>
              <p className="mt-1 font-medium text-ink">{f.title}</p>
              <p className="mt-2 text-sm leading-relaxed text-ink-muted">{f.body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section id="how-it-works" className="border-t border-hairline bg-surface/60">
        <div className="mx-auto max-w-6xl px-6 py-16">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-brand">How it works</p>
          <h2 className="mt-3 max-w-xl font-display text-3xl font-semibold text-ink">
            Four steps, one continuous pipeline.
          </h2>
          <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s) => (
              <div key={s.ref} className="rounded-xl border border-hairline bg-surface p-5">
                <span className="font-mono text-[11px] tracking-wider text-ink-muted">{s.ref}</span>
                <s.icon size={20} className="mt-3 text-brand" />
                <p className="mt-3 font-medium text-ink">{s.title}</p>
                <p className="mt-1.5 text-sm leading-relaxed text-ink-muted">{s.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="mx-auto max-w-6xl px-6 py-16 text-center">
        <h2 className="font-display text-2xl font-semibold text-ink sm:text-3xl">
          Not sure about a posting? Run it through the scanner.
        </h2>
        <p className="mx-auto mt-3 max-w-md text-sm text-ink-muted">
          Free, instant, and no account required.
        </p>
        <Link
          to="/analyze"
          className="mt-6 inline-flex items-center gap-2 rounded-lg bg-brand px-6 py-3 text-sm font-semibold text-white transition-colors hover:bg-brand-dim"
        >
          Scan a job posting <ArrowRight size={16} />
        </Link>
      </section>
    </div>
  );
}
