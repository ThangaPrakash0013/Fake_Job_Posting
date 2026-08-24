import { ScanLine } from "lucide-react";

export default function LoadingScanner({ label = "Scanning posting..." }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-16 text-center">
      <span className="relative flex h-14 w-14 items-center justify-center rounded-full bg-instrument text-white">
        <ScanLine size={22} className="animate-pulse" />
        <span className="absolute inset-0 rounded-full border-2 border-brand/40 animate-ping" />
      </span>
      <p className="font-mono text-xs uppercase tracking-wider text-ink-muted">{label}</p>
    </div>
  );
}
