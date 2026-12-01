import { useSyncExternalStore } from "react";
import { createHealthMonitor } from "./healthMonitor.mjs";

async function fetchHealth() {
  const response = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/live`, {
    credentials: "include",
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });
  if (response.status === 429) return { status: 429, healthy: false };
  if (!response.ok) return { status: response.status, healthy: false };
  const data = await response.json();
  return {
    status: response.status,
    healthy: data.status === "alive",
    checkedAt: new Date().toISOString(),
  };
}

const monitor = createHealthMonitor({ fetchHealth });

export function useHealthStatus() {
  return useSyncExternalStore(monitor.subscribe, monitor.getSnapshot, monitor.getSnapshot);
}
