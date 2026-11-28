import { useSyncExternalStore } from "react";
import { createHealthMonitor } from "./healthMonitor.mjs";

async function fetchHealth() {
  const response = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/health`, {
    credentials: "include",
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });
  if (response.status === 429) return { status: 429, healthy: false };
  if (!response.ok) return { status: response.status, healthy: false };
  const data = await response.json();
  return {
    status: response.status,
    healthy: data.status === "ok",
    database: data.database === "connected" ? "connected" : null,
    checkedAt: data.checked_at ?? "",
  };
}

const monitor = createHealthMonitor({ fetchHealth });

export function useHealthStatus() {
  return useSyncExternalStore(monitor.subscribe, monitor.getSnapshot, monitor.getSnapshot);
}
