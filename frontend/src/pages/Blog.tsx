import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getBlogPosts } from "../../lib/api";
import type { BlogPostSummary } from "../../types/blogPost";
import PageMeta from "../PageMeta";
import PageSkeleton from "../../components/PageSkeleton";

export default function Blog() {
  const [posts, setPosts] = useState<BlogPostSummary[]>([]);
  const [loaded, setLoaded] = useState(false);
  useEffect(() => { getBlogPosts().then(setPosts).catch(() => setPosts([])).finally(() => setLoaded(true)); }, []);
  return <>
    <PageMeta title="Writing — Kamal Kishor" description="Notes on software engineering, backend development, applied AI, and lessons from building projects." />
    <div className="mx-auto max-w-5xl px-6 py-16 sm:py-20">
      <p className="mb-2 font-mono text-sm text-[var(--color-status-live)]">Engineering notes</p>
      <h1 className="mb-2 font-mono text-3xl font-semibold">Writing</h1>
      <p className="mb-10 max-w-lg text-[var(--color-text-muted)]">Ideas, project notes, and lessons from building software across backend systems, AI, and connected devices.</p>
      {!loaded ? <PageSkeleton rows={4} /> : posts.length ? <ul className="flex flex-col">{posts.map((post) => <li key={post.id} className="border-b border-[var(--color-border)] first:border-t">
        <Link to={`/blog/${post.slug}`} className="flex min-w-0 items-center gap-4 py-5 transition-colors hover:text-[var(--color-accent)] sm:gap-6">
          {post.cover_image_url && <img src={post.cover_image_url} alt={post.cover_image_alt_text || ""} width={112} height={72} loading="lazy" className="h-[64px] w-[96px] shrink-0 rounded object-cover sm:h-[72px] sm:w-28" />}
          <div className="min-w-0 flex-1">
            <h2 className="mb-1 break-words font-medium leading-snug">{post.title}</h2>
            <p className="mb-2 line-clamp-1 text-sm text-[var(--color-text-muted)]">{post.summary}</p>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs text-[var(--color-text-muted)]">{post.reading_time_minutes} min read</span>
              {post.tags.map((tag) => <span key={tag} className="rounded-full border border-[var(--color-border)] px-2 py-0.5 font-mono text-xs text-[var(--color-text-muted)]">{tag}</span>)}
            </div>
          </div>
          <span aria-hidden="true" className="shrink-0 font-mono text-[var(--color-accent)]">→</span>
        </Link>
      </li>)}</ul> : <p className="font-mono text-sm">New writing is in progress.</p>}
    </div>
  </>;
}
