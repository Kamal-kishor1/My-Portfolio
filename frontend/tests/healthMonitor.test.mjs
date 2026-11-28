import assert from "node:assert/strict";
import test from "node:test";
import { createHealthMonitor } from "../lib/healthMonitor.mjs";

function fakeClock() {
  let time = 0;
  let nextId = 1;
  const scheduled = new Map();
  const timers = {
    setTimeout(callback, delay) {
      const id = nextId++;
      scheduled.set(id, { callback, at: time + delay, interval: 0 });
      return id;
    },
    clearTimeout(id) { scheduled.delete(id); },
    setInterval(callback, interval) {
      const id = nextId++;
      scheduled.set(id, { callback, at: time + interval, interval });
      return id;
    },
    clearInterval(id) { scheduled.delete(id); },
  };
  return {
    timers,
    now: () => time,
    advance(milliseconds) {
      const target = time + milliseconds;
      while (true) {
        const next = [...scheduled.entries()].filter(([, task]) => task.at <= target).sort((a, b) => a[1].at - b[1].at)[0];
        if (!next) break;
        const [id, task] = next;
        time = task.at;
        if (task.interval) task.at += task.interval;
        else scheduled.delete(id);
        task.callback();
      }
      time = target;
    },
  };
}

test("a health 429 is shown as rate limited and never as offline", async () => {
  const results = [
    { status: 200, healthy: true, database: "connected" },
    { status: 429, healthy: false },
  ];
  const clock = fakeClock();
  const monitor = createHealthMonitor({ fetchHealth: async () => results.shift(), now: clock.now, timers: clock.timers });
  await monitor.checkHealth(true);
  assert.equal(monitor.getSnapshot().status, "online");
  await monitor.checkHealth(true);
  assert.equal(monitor.getSnapshot().status, "rate-limited");
  clock.advance(90_000);
  assert.equal(monitor.getSnapshot().status, "rate-limited");
});

test("repeated health failures move from starting to unavailable after the grace period and recover", async () => {
  const results = [
    { status: 503, healthy: false },
    { status: 200, healthy: true, database: "connected" },
  ];
  const clock = fakeClock();
  const monitor = createHealthMonitor({ fetchHealth: async () => results.shift(), now: clock.now, timers: clock.timers });
  await monitor.checkHealth(true);
  assert.equal(monitor.getSnapshot().status, "starting");
  clock.advance(74_999);
  assert.equal(monitor.getSnapshot().status, "starting");
  clock.advance(1);
  assert.equal(monitor.getSnapshot().status, "unavailable");
  await monitor.checkHealth(true);
  assert.equal(monitor.getSnapshot().status, "online");
});
