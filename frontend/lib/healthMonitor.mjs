export function createHealthMonitor({
  fetchHealth,
  cacheMs = 45_000,
  wakeAfterMs = 3_000,
  unavailableAfterMs = 75_000,
  now = Date.now,
  timers = globalThis,
}) {
  const listeners = new Set();
  let snapshot = { status: "checking", database: null, checkedAt: "" };
  let lastChecked = 0;
  let inFlight;
  let pollTimer;
  let failureTimer;
  let failureStartedAt = null;

  function publish(next) {
    snapshot = next;
    listeners.forEach((listener) => listener());
  }

  function startFailureWindow() {
    if (failureStartedAt === null) {
      failureStartedAt = now();
      publish({ ...snapshot, status: "starting", database: null });
      failureTimer = timers.setTimeout(() => {
        if (failureStartedAt !== null) publish({ ...snapshot, status: "unavailable", database: null });
      }, unavailableAfterMs);
    } else if (now() - failureStartedAt >= unavailableAfterMs) {
      publish({ ...snapshot, status: "unavailable", database: null });
    }
  }

  async function checkHealth(force = false) {
    if (inFlight) return inFlight;
    if (!force && now() - lastChecked < cacheMs) return;

    const wakeTimer = timers.setTimeout(() => {
      if (snapshot.status === "checking") publish({ ...snapshot, status: "starting" });
    }, wakeAfterMs);

    inFlight = (async () => {
      try {
        const result = await fetchHealth();
        lastChecked = now();
        if (result.status === 429) {
          failureStartedAt = null;
          if (failureTimer !== undefined) timers.clearTimeout(failureTimer);
          failureTimer = undefined;
          publish({ ...snapshot, status: "rate-limited", database: null });
          return;
        }
        if (result.healthy) {
          failureStartedAt = null;
          if (failureTimer !== undefined) timers.clearTimeout(failureTimer);
          failureTimer = undefined;
          publish({ status: "online", database: result.database ?? null, checkedAt: result.checkedAt ?? "" });
        } else {
          startFailureWindow();
        }
      } catch {
        lastChecked = now();
        startFailureWindow();
      } finally {
        timers.clearTimeout(wakeTimer);
        inFlight = undefined;
      }
    })();
    return inFlight;
  }

  function subscribe(listener) {
    listeners.add(listener);
    if (listeners.size === 1) {
      void checkHealth();
      pollTimer = timers.setInterval(() => void checkHealth(), cacheMs);
    }
    return () => {
      listeners.delete(listener);
      if (listeners.size === 0 && pollTimer !== undefined) {
        timers.clearInterval(pollTimer);
        pollTimer = undefined;
      }
    };
  }

  return { subscribe, getSnapshot: () => snapshot, checkHealth };
}
