"use client";

import { useEffect, useState } from "react";
import { listMedia } from "@/lib/api/media";
import { looksLikeImage, type MediaItem } from "@/types/media";

export function MediaPicker({ label, value, onChange }: { label: string; value: number | null; onChange: (id: number | null) => void }) {
  const [items, setItems] = useState<MediaItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { let live = true; listMedia().then((data) => { if (live) setItems(data.filter(looksLikeImage)); }).catch(() => { if (live) setError("Could not load media."); }); return () => { live = false; }; }, []);
  const selected = items.find((item) => item.id === value);
  return <div className="space-y-2">
    <label className="block"><span className="admin-modal-label mb-1.5 block font-mono text-xs font-semibold uppercase tracking-wider">{label}</span>
      <select value={value ?? ""} onChange={(event) => onChange(event.target.value ? Number(event.target.value) : null)} className="admin-modal-field w-full rounded-md px-3 py-3 font-mono text-sm outline-none focus:border-[var(--admin-accent)]">
        <option value="">No image</option>{items.map((item) => <option key={item.id} value={item.id}>{item.filename}{item.alt_text ? ` — ${item.alt_text}` : " — missing alt text"}</option>)}
      </select>
    </label>
    {error && <p role="status" className="font-mono text-xs text-[var(--admin-danger)]">{error}</p>}
    {selected && <div className="flex items-center gap-3 rounded border border-[var(--admin-border)] p-2"><img src={selected.url} alt={selected.alt_text ?? ""} className="h-16 w-24 rounded object-cover" /><div className="min-w-0"><p className="truncate font-mono text-xs text-[var(--admin-text)]">{selected.filename}</p><p className="truncate font-mono text-[10px] text-[var(--admin-text-muted)]">{selected.alt_text || "Missing alt text"}</p></div></div>}
    {!items.length && !error && <p className="font-mono text-xs text-[var(--admin-text-muted)]">No image media available yet.</p>}
  </div>;
}
