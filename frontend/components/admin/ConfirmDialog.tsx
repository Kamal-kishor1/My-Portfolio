export function ConfirmDialog({
  title,
  message,
  confirmLabel = "DELETE PERMANENTLY",
  busy = false,
  onConfirm,
  onCancel,
}: {
  title: string;
  message: string;
  confirmLabel?: string;
  busy?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  return <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/70 p-4" role="presentation" onClick={(event) => event.target === event.currentTarget && onCancel()}>
    <section role="alertdialog" aria-modal="true" aria-labelledby="confirm-dialog-title" className="w-full max-w-md rounded-lg border border-[var(--admin-danger)]/50 bg-[var(--admin-surface)] p-6 shadow-2xl">
      <h2 id="confirm-dialog-title" className="font-mono text-sm font-bold text-[var(--admin-danger)]">{title}</h2>
      <p className="mt-3 text-sm leading-relaxed text-[var(--admin-text-muted)]">{message}</p>
      <div className="mt-6 flex justify-end gap-3">
        <button type="button" onClick={onCancel} disabled={busy} className="rounded border border-[var(--admin-border)] px-4 py-2 font-mono text-xs text-[var(--admin-text)]">CANCEL</button>
        <button type="button" onClick={onConfirm} disabled={busy} className="rounded bg-[var(--admin-danger)] px-4 py-2 font-mono text-xs font-semibold text-white disabled:opacity-60">{busy ? "DELETING…" : confirmLabel}</button>
      </div>
    </section>
  </div>;
}
