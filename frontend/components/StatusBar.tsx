"use client";

import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";

type Status = "checking" | "online" | "offline";

export default function StatusBar() {
  const [status, setStatus] = useState<Status>("checking");
  const [dbStatus, setDbStatus] = useState<string | null>(null);
  const [checkedAt, setCheckedAt] = useState<string>("");

  useEffect(() => {
    let cancelled = false;

    async function check() {
      const data = await getHealth();
      if (cancelled) return;
      if (data && data.status === "ok") {
        setStatus("online");
        setDbStatus(data.database ?? null);
      } else {
        setStatus("offline");
        setDbStatus(null);
      }
      setCheckedAt(data?.checked_at ? new Date(data.checked_at).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" }) : "");
    }

    check();
    const interval = setInterval(check, 30000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  const dotColor =
    status === "online" ? "bg-[var(--color-status-live)]" : status === "offline" ? "bg-red-500" : "bg-[var(--color-text-muted)]";
  const label =
    status === "online" ? "api: online" : status === "offline" ? "api: offline" : "api: checking\u2026";

  return (
    <div className="border-b border-[var(--color-border)] bg-[var(--color-surface)]/50">
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-2 whitespace-nowrap px-4 py-1.5 font-mono text-[11px] text-[var(--color-text-muted)] sm:px-6">
        <div className="flex min-w-0 items-center gap-2">
          <span
            className={`inline-block h-1.5 w-1.5 rounded-full ${dotColor} ${
              status === "online" ? "animate-pulse" : ""
            }`}
            aria-hidden="true"
          />
          <span>{label}</span>
          {dbStatus === "connected" && <>
            <span className="text-[var(--color-border)]">/</span>
            <span>db: connected</span>
          </>}
        </div>
        {checkedAt && <span className="hidden shrink-0 sm:block">last check {checkedAt}</span>}
      </div>
    </div>
  );
}
