import type { ButtonHTMLAttributes, ReactNode } from "react";

export function PrimaryButton({
  children,
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      className={`rounded-lg bg-gradient-to-r from-luminara-gold-dim to-luminara-gold px-6 py-3 font-body text-sm font-semibold text-luminara-bg shadow-lg shadow-luminara-gold/20 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50 ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function SecondaryButton({
  children,
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      className={`rounded-lg border border-luminara-border bg-transparent px-5 py-2.5 font-body text-sm text-white/90 transition hover:border-luminara-gold/50 hover:text-luminara-gold ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function GhostLink({
  children,
  onClick,
}: {
  children: ReactNode;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="font-body text-sm text-luminara-muted underline-offset-2 hover:text-luminara-gold hover:underline"
    >
      {children}
    </button>
  );
}

export function CheckRow({
  status,
  label,
  detail,
}: {
  status: "pending" | "running" | "ok" | "warn" | "fail";
  label: string;
  detail?: string;
}) {
  const icon =
    status === "ok"
      ? "✓"
      : status === "warn"
        ? "!"
        : status === "fail"
          ? "×"
          : status === "running"
            ? "…"
            : "○";

  const color =
    status === "ok"
      ? "text-emerald-400"
      : status === "warn"
        ? "text-amber-400"
        : status === "fail"
          ? "text-red-400"
          : status === "running"
            ? "text-luminara-gold animate-pulse"
            : "text-luminara-muted";

  return (
    <li className="flex gap-3 rounded-lg border border-luminara-border/60 bg-luminara-surface/80 px-4 py-3 animate-slide-up">
      <span
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-luminara-border font-display text-lg ${color}`}
      >
        {icon}
      </span>
      <div>
        <p className="font-body text-sm text-white">{label}</p>
        {detail && (
          <p className="mt-0.5 font-body text-xs text-luminara-muted">{detail}</p>
        )}
      </div>
    </li>
  );
}

export function ProgressBar({ percent }: { percent: number }) {
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-luminara-border/40">
      <div
        className="h-full rounded-full bg-gradient-to-r from-luminara-gold-dim to-luminara-gold transition-all duration-500"
        style={{ width: `${Math.min(100, Math.max(0, percent))}%` }}
      />
    </div>
  );
}
