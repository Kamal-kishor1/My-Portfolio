type ReorderHandleProps = {
  label: string;
  index: number;
  count: number;
  groupId: string;
  onMove: (from: number, to: number) => void;
};

export function ReorderHandle({ label, index, count, groupId, onMove }: ReorderHandleProps) {
  return <div className="flex shrink-0 items-center gap-1" aria-label={`Reorder ${label}`}>
    <button
      type="button"
      draggable
      aria-label={`Drag to reorder ${label}`}
      title="Drag to reorder"
      onDragStart={(event) => { event.dataTransfer.effectAllowed = "move"; event.dataTransfer.setData("text/plain", JSON.stringify({ groupId, index })); }}
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => { event.preventDefault(); try { const payload = JSON.parse(event.dataTransfer.getData("text/plain")) as { groupId: string; index: number }; if (payload.groupId === groupId && Number.isInteger(payload.index)) onMove(payload.index, index); } catch { /* Ignore drops from unrelated draggable content. */ } }}
      className="cursor-grab touch-none rounded px-1 text-base text-[var(--admin-text-faint)] active:cursor-grabbing"
    >⠿</button>
    <button type="button" aria-label={`Move ${label} up`} disabled={index === 0} onClick={() => onMove(index, index - 1)} className="rounded px-1 text-[var(--admin-text-muted)] disabled:opacity-30">↑</button>
    <button type="button" aria-label={`Move ${label} down`} disabled={index === count - 1} onClick={() => onMove(index, index + 1)} className="rounded px-1 text-[var(--admin-text-muted)] disabled:opacity-30">↓</button>
  </div>;
}
