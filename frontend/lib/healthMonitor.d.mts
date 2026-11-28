export type HealthStatus = "checking" | "starting" | "online" | "rate-limited" | "unavailable";
export type HealthSnapshot = { status: HealthStatus; database: string | null; checkedAt: string };
export type HealthResult = { status: number; healthy: boolean; database?: string | null; checkedAt?: string };
export function createHealthMonitor(options: {
  fetchHealth: () => Promise<HealthResult>;
  cacheMs?: number;
  wakeAfterMs?: number;
  unavailableAfterMs?: number;
  now?: () => number;
  timers?: {
    setTimeout: typeof setTimeout;
    clearTimeout: typeof clearTimeout;
    setInterval: typeof setInterval;
    clearInterval: typeof clearInterval;
  };
}): {
  subscribe: (listener: () => void) => () => void;
  getSnapshot: () => HealthSnapshot;
  checkHealth: (force?: boolean) => Promise<void> | undefined;
};
