import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getResumeDownloadUrl, getResumePreviewUrl, getSiteSettings } from "../../lib/api";
import PageMeta from "../PageMeta";

export default function Resume() {
  const [available, setAvailable] = useState<boolean | null>(null);
  const [previewReady, setPreviewReady] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    getSiteSettings().then(async (settings) => {
      if (!active) return;
      setAvailable(settings.resume_available);
      if (!settings.resume_available) { setPreviewReady(false); return; }
      try {
        const response = await fetch(getResumePreviewUrl(), { method: "HEAD", cache: "no-store" });
        if (active) setPreviewReady(response.ok && response.headers.get("content-type")?.includes("application/pdf") === true);
      } catch {
        if (active) setPreviewReady(false);
      }
    }).catch(() => { if (active) { setAvailable(false); setPreviewReady(false); } });
    return () => { active = false; };
  }, []);

  return <>
    <PageMeta title="Résumé — Kamal Kishor" description="Preview or download Kamal Kishor’s résumé. Explore separate pages for experience and technical skills." />
    <main className="mx-auto max-w-5xl px-6 py-12 sm:py-16">
      <header className="mb-8 flex flex-wrap items-end justify-between gap-5">
        <div>
          <p className="mb-3 font-mono text-sm text-[var(--color-text-muted)]">Experience · Education · Skills</p>
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Résumé</h1>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--color-text-muted)]">The résumé PDF is shown below. Detailed <Link className="text-[var(--color-accent)] underline" to="/experience">experience</Link> and <Link className="text-[var(--color-accent)] underline" to="/skills">skills</Link> remain available on their own pages.</p>
        </div>
        {available && <a href={getResumeDownloadUrl()} className="inline-flex rounded-sm bg-[var(--color-accent)] px-4 py-2 font-medium text-[var(--color-bg)] transition-opacity hover:opacity-90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)]">Download PDF</a>}
      </header>
      {available === null || (available && previewReady === null) ? <div className="min-h-[70vh] animate-pulse rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)]" aria-label="Loading résumé preview" /> : available && previewReady ? <>
        <iframe title="Kamal Kishor résumé PDF preview" src={getResumePreviewUrl()} className="hidden h-[80vh] min-h-[70vh] w-full rounded-lg border border-[var(--color-border)] bg-white sm:block" />
        <p className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-5 text-sm text-[var(--color-text-muted)] sm:hidden">PDF preview may not work on this screen. Use Download PDF to view the résumé.</p>
      </> : <section className="rounded-lg border border-dashed border-[var(--color-border)] bg-[var(--color-surface)] p-8"><h2 className="text-xl font-semibold">Preview unavailable</h2><p className="mt-2 text-sm text-[var(--color-text-muted)]">The PDF preview could not be reached. Use Download PDF if it is available, or browse <Link className="text-[var(--color-accent)] underline" to="/experience">experience</Link> and <Link className="text-[var(--color-accent)] underline" to="/skills">skills</Link>.</p>{available && <a href={getResumeDownloadUrl()} className="mt-5 inline-flex rounded-sm bg-[var(--color-accent)] px-4 py-2 font-medium text-[var(--color-bg)]">Download PDF</a>}</section>}
    </main>
  </>;
}
