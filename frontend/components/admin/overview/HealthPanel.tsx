"use client";

import { useHealthStatus } from "@/lib/healthStatus";

export function HealthPanel({ className }: { className?: string }) {
  const { status: state, database, checkedAt } = useHealthStatus();

  const dotColor =
    state === "online" ? "bg-[var(--admin-accent)]" : state === "unavailable" ? "bg-[var(--admin-danger)]" : "animate-pulse bg-[var(--admin-text-muted)]";

  return (
    <div className={`rounded-lg border border-[var(--admin-border)] bg-[var(--admin-surface)] p-6 ${className || ""}`}>
      <div className="flex items-center justify-between">
        <h2 className="font-mono text-[11px] font-bold tracking-[0.2em] text-[var(--admin-text)]">SYSTEM HEALTH</h2>
        {checkedAt && (
          <span className="font-mono text-[9px] text-[var(--admin-text-muted)]">
            last check {new Date(checkedAt).toLocaleTimeString()}
          </span>
        )}
      </div>
      <div className="mt-4 flex items-center gap-2 font-mono text-xs">
        <span className={`h-2 w-2 rounded-full ${dotColor}`} />
        <span className="text-[var(--admin-text)] font-semibold">api: {state === "checking" ? "checking…" : state}</span>
      </div>
      {database && <div className="mt-2 font-mono text-xs text-[var(--admin-text-muted)]">db: {database}</div>}
    </div>
  );
}
