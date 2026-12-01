type CachedValue = { value: unknown; expiresAt: number };

const TTL_MS = 30_000;
const cache = new Map<string, CachedValue>();
const pending = new Map<string, Promise<unknown>>();
let generation = 0;

export function invalidatePublicApiCache() {
  generation += 1;
  cache.clear();
  pending.clear();
}

export function cachedPublicRequest<T>(key: string, request: () => Promise<T>): Promise<T> {
  const hit = cache.get(key);
  if (hit && hit.expiresAt > Date.now()) return Promise.resolve(hit.value as T);
  const existing = pending.get(key);
  if (existing) return existing as Promise<T>;
  const requestGeneration = generation;
  const promise = request().then((value) => {
    if (requestGeneration === generation) cache.set(key, { value, expiresAt: Date.now() + TTL_MS });
    return value;
  }).finally(() => pending.delete(key));
  pending.set(key, promise);
  return promise;
}
