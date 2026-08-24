import { useEffect, useState } from "react";

const TIERS = {
  LOW: { color: "var(--color-risk-low)", bg: "var(--color-risk-low-bg)", label: "Low risk" },
  MEDIUM: { color: "var(--color-risk-medium)", bg: "var(--color-risk-medium-bg)", label: "Medium risk" },
  HIGH: { color: "var(--color-risk-high)", bg: "var(--color-risk-high-bg)", label: "High risk" },
  CRITICAL: { color: "var(--color-risk-critical)", bg: "var(--color-risk-critical-bg)", label: "Critical risk" },
};

/**
 * Radial "instrument" gauge — the signature visual element used on the
 * hero, the analyzer results panel, and history rows. An arc sweeps from
 * 0-100 and is colored by risk tier, echoing a diagnostic scanner readout.
 */
export default function RiskGauge({ score = 0, level = "LOW", size = 200, animateSweep = true }) {
  const [displayScore, setDisplayScore] = useState(animateSweep ? 0 : score);
  const tier = TIERS[level] || TIERS.LOW;

  useEffect(() => {
    if (!animateSweep) {
      setDisplayScore(score);
      return;
    }
    let raf;
    const duration = 900;
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplayScore(Math.round(eased * score));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [score]);

  const stroke = size * 0.09;
  const radius = size / 2 - stroke;
  const circumference = 2 * Math.PI * radius;
  const arcFraction = 0.75; // 270° sweep, leaving a 90° gap at the bottom
  const arcLength = circumference * arcFraction;
  const offset = arcLength - (displayScore / 100) * arcLength;
  const rotation = 135; // start angle so the gap sits at the bottom

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--color-hairline)"
          strokeWidth={stroke}
          strokeDasharray={`${arcLength} ${circumference}`}
          strokeDashoffset={0}
          strokeLinecap="round"
          transform={`rotate(${rotation} ${size / 2} ${size / 2})`}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={tier.color}
          strokeWidth={stroke}
          strokeDasharray={`${arcLength} ${circumference}`}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform={`rotate(${rotation} ${size / 2} ${size / 2})`}
          style={{ transition: animateSweep ? "none" : "stroke-dashoffset 0.4s ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display font-semibold" style={{ fontSize: size * 0.26, color: "var(--color-ink)", lineHeight: 1 }}>
          {displayScore}
        </span>
        <span className="font-mono uppercase tracking-wider mt-1" style={{ fontSize: size * 0.052, color: "var(--color-ink-muted)" }}>
          / 100
        </span>
      </div>
    </div>
  );
}

export function RiskBadge({ level }) {
  const tier = TIERS[level] || TIERS.LOW;
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-mono text-xs font-medium uppercase tracking-wider"
      style={{ background: tier.bg, color: tier.color }}
    >
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: tier.color }} />
      {level}
    </span>
  );
}

export { TIERS };
