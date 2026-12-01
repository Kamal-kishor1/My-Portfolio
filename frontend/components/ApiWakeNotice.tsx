import { useEffect, useState } from "react";

export default function ApiWakeNotice() {
  const [active, setActive] = useState(false);
  useEffect(() => {
    const handle = (event: Event) => setActive((event as CustomEvent<{ count: number }>).detail.count > 0);
    window.addEventListener("portfolio:api-slow", handle);
    return () => window.removeEventListener("portfolio:api-slow", handle);
  }, []);
  if (!active) return null;
  return <div role="status" className="border-b border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-2 text-center font-mono text-xs text-[var(--color-text-muted)]">Waking up the API…</div>;
}
