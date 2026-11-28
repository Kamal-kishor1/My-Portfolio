import { useSyncExternalStore } from "react";

export type HealthStatus = "checking" | "starting" | "online" | "offline";
export type HealthSnapshot = { status: HealthStatus; database: string | null; checkedAt: string };

const CACHE_MS = 45_000;
const WAKE_AFTER_MS = 3_000;
const listeners = new Set<() => void>();
let snapshot: HealthSnapshot = { status: "checking", database: null, checkedAt: "" };
let lastChecked = 0;
let pollTimer: ReturnType<typeof setInterval> | undefined;
let inFlight: Promise<void> | undefined;

function publish(next: HealthSnapshot) {
  snapshot = next;
  listeners.forEach((listener) => listener());
}

async function checkHealth() {
  if (inFlight || Date.now() - lastChecked < CACHE_MS) return inFlight;
  const wakeTimer = setTimeout(() => {
    if (snapshot.status === "checking") publish({ ...snapshot, status: "starting" });
  }, WAKE_AFTER_MS);
  inFlight = (async () => {
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/health`, { credentials: "include", cache: "no-store", signal: AbortSignal.timeout(10_000) });
      const data = await response.json();
      lastChecked = Date.now();
      if (response.ok && data.status === "ok") {
        publish({ status: "online", database: data.database === "connected" ? "connected" : null, checkedAt: data.checked_at ?? "" });
      } else {
        publish({ status: snapshot.status === "online" ? "offline" : "starting", database: null, checkedAt: data.checked_at ?? "" });
      }
    } catch {
      lastChecked = Date.now();
      publish({ status: snapshot.status === "online" ? "offline" : "starting", database: null, checkedAt: "" });
    } finally {
      clearTimeout(wakeTimer);
      inFlight = undefined;
    }
  })();
  return inFlight;
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  if (listeners.size === 1) {
    void checkHealth();
    pollTimer = setInterval(() => void checkHealth(), CACHE_MS);
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0 && pollTimer) {
      clearInterval(pollTimer);
      pollTimer = undefined;
    }
  };
}

export function useHealthStatus() {
  return useSyncExternalStore(subscribe, () => snapshot, () => snapshot);
}
