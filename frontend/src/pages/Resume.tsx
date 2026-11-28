import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getResumeDownloadUrl, getResumePreviewUrl, getSiteSettings } from "../../lib/api";
import PageMeta from "../PageMeta";

export default function Resume() {
  const [available, setAvailable] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    getSiteSettings().then((settings) => { if (active) setAvailable(settings.resume_available); }).catch(() => { if (active) setAvailable(false); });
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
      {available === null ? <div className="min-h-[70vh] animate-pulse rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)]" aria-label="Loading résumé preview" /> : available ? <iframe title="Kamal Kishor résumé PDF preview" src={getResumePreviewUrl()} className="min-h-[70vh] w-full rounded-lg border border-[var(--color-border)] bg-white sm:h-[80vh]" /> : <section className="rounded-lg border border-dashed border-[var(--color-border)] bg-[var(--color-surface)] p-8"><h2 className="text-xl font-semibold">Résumé PDF unavailable</h2><p className="mt-2 text-sm text-[var(--color-text-muted)]">The PDF has not been added to the site yet. You can still browse <Link className="text-[var(--color-accent)] underline" to="/experience">experience</Link> and <Link className="text-[var(--color-accent)] underline" to="/skills">skills</Link>.</p></section>}
    </main>
  </>;
}
