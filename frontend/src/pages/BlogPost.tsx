import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getBlogPost } from "../../lib/api";
import { firstParagraph, parseBlogContent, readingTime, slugHeading, stripMarkdown } from "../../lib/blogContent";
import type { BlogPost as BlogPostType } from "../../types/blogPost";
import MarkdownArticle from "../../components/MarkdownArticle";
import PageMeta from "../PageMeta";
import PageSkeleton from "../../components/PageSkeleton";

type Heading = { text: string; id: string; depth: number };
function headings(markdown: string): Heading[] {
  const seen = new Map<string, number>();
  return [...markdown.matchAll(/^(#{2,3})\s+(.+)\s*$/gm)].map((match) => {
    const text = match[2].trim();
    const base = slugHeading(text);
    const count = seen.get(base) ?? 0;
    seen.set(base, count + 1);
    return { text, id: count ? `${base}-${count}` : base, depth: match[1].length };
  });
}

export default function BlogPostPage() {
  const { slug = "" } = useParams();
  const [post, setPost] = useState<BlogPostType | null | false>(null);
  const [coverLoaded, setCoverLoaded] = useState(false);
  const [coverFailed, setCoverFailed] = useState(false);
  useEffect(() => {
    let active = true;
    setPost(null);
    setCoverLoaded(false);
    setCoverFailed(false);
    getBlogPost(slug).then((result) => { if (active) setPost(result); }).catch(() => { if (active) setPost(false); });
    return () => { active = false; };
  }, [slug]);

  if (post === null) return <div className="mx-auto max-w-5xl space-y-8 px-6 py-16"><PageSkeleton rows={1} /><PageSkeleton rows={4} /></div>;
  if (post === false) return <div className="mx-auto max-w-5xl px-6 py-20"><h1>Post not found</h1><Link to="/blog">Back to writing</Link></div>;

  const parsed = parseBlogContent(post.content);
  const firstH1 = parsed.body.match(/^#\s+(.+)\s*$/m)?.[1]?.trim();
  const body = firstH1?.localeCompare(post.title.trim(), undefined, { sensitivity: "accent" }) === 0
    ? parsed.body.replace(/^#\s+.+(?:\r?\n|$)/m, "")
    : parsed.body;
  const description = post.summary?.trim() || firstParagraph(parsed.body) || stripMarkdown(parsed.body).slice(0, 155);
  const wordCount = stripMarkdown(parsed.body).split(/\s+/).filter(Boolean).length;
  const toc = wordCount >= 2000 ? headings(body) : [];
  return <>
    <PageMeta
      title={`${post.title} — Kamal Kishor`}
      description={description}
      datePublished={post.published_at}
      ogImageUrl={post.cover_image_url}
      ogImageAlt={post.cover_image_alt_text}
    />
    <div className="mx-auto max-w-5xl px-6 py-12 sm:py-16">
      <div className="mb-8"><Link to="/blog" className="font-mono text-sm text-[var(--color-accent)] hover:underline">← Back to writing</Link></div>
      <header className="mb-10 max-w-[720px]">
        <p className="mb-4 font-mono text-xs text-[var(--color-text-muted)]">{readingTime(parsed.body)} min read</p>
        <h1 className="mb-6 break-words font-mono text-3xl font-semibold leading-tight sm:text-4xl">{post.title}</h1>
        {parsed.tags.length > 0 && <ul className="flex flex-wrap gap-2" aria-label="Article tags">{parsed.tags.map((tag) => <li key={tag} className="rounded-full border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-1 font-mono text-xs text-[var(--color-text-muted)]">{tag}</li>)}</ul>}
      </header>
      {post.cover_image_url && !coverFailed && <div className="mb-12 aspect-[16/9] overflow-hidden rounded-xl bg-[var(--color-surface)]">
        <img src={post.cover_image_url} alt={post.cover_image_alt_text || ""} width={1200} height={675} loading="lazy" onLoad={() => setCoverLoaded(true)} onError={() => { setCoverLoaded(false); setCoverFailed(true); }} className={`h-full w-full object-cover transition-opacity ${coverLoaded ? "opacity-100" : "opacity-0"}`} />
      </div>}
      {toc.length >= 2 && <nav aria-label="Table of contents" className="mb-12 max-w-[720px] rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
        <h2 className="mb-3 font-mono text-sm font-semibold">On this page</h2>
        <ol className="space-y-2 text-sm">{toc.map((heading) => <li key={`${heading.id}-${heading.depth}`} className={heading.depth === 3 ? "ml-4" : ""}><a className="text-[var(--color-accent)] hover:underline" href={`#${heading.id}`}>{heading.text}</a></li>)}</ol>
      </nav>}
      {post.related_project && <p className="mb-8 max-w-[720px] rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-3 text-sm text-[var(--color-text-muted)]">About project: <Link to={`/projects/${post.related_project.slug}`} className="text-[var(--color-accent)] hover:underline">{post.related_project.title}</Link></p>}
      <article className="blog-article min-w-0 max-w-[720px] text-[var(--color-text)]">
        <MarkdownArticle content={body} />
      </article>
    </div>
  </>;
}
