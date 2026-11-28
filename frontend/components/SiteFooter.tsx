export default function SiteFooter() {
  return (
    <footer className="mt-8 border-t border-[var(--color-border)]">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-6 py-8 font-mono text-xs text-[var(--color-text-muted)]">
        <span>&copy; {new Date().getFullYear()} Kamal Kishor</span>
        <span>React · FastAPI · Neon PostgreSQL · Neon Object Storage</span>
      </div>
    </footer>
  );
}

