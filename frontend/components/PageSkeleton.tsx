export default function PageSkeleton({ rows = 3 }: { rows?: number }) {
  return <div role="status" aria-label="Loading content" className="space-y-5">
    {Array.from({ length: rows }, (_, index) => <div key={index} className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-6">
      <div className="h-4 w-1/3 animate-pulse rounded bg-[var(--color-surface-hover)]" />
      <div className="mt-4 h-3 w-full animate-pulse rounded bg-[var(--color-surface-hover)]" />
      <div className="mt-2 h-3 w-2/3 animate-pulse rounded bg-[var(--color-surface-hover)]" />
    </div>)}
  </div>;
}
