"use client";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { BlogPost, BlogPostInput } from "@/types/blogPost";
import { EMPTY_POST_INPUT } from "@/types/blogPost";
import type { Project } from "@/types/project";
import { listProjects } from "@/lib/api/projects";
import { MediaPicker } from "../MediaPicker";

function slugify(title: string): string {
  return title
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

type ViewMode = "edit" | "split" | "preview";

function getContentWarnings(title: string, slug: string, content: string): string[] {
  const warnings: string[] = [];
  const bodyH1 = content.match(/^#\s+(.+)\s*$/m)?.[1]?.trim();
  if (!bodyH1) {
    warnings.push("The body has no H1 heading.");
  } else if (bodyH1.localeCompare(title.trim(), undefined, { sensitivity: "accent" }) !== 0) {
    warnings.push(`Body H1 differs from the title (H1: “${bodyH1}”).`);
  }
  const hasFrontMatter = /^---\s*\r?\n[\s\S]*?\r?\n---\s*(?:\r?\n|$)/.test(content);
  const hasRawTags = /^Tags:\s*(?:\[[^\]]*\]|.+)$/im.test(content);
  if (hasFrontMatter || hasRawTags) {
    warnings.push("Raw front matter or Tags metadata is present in the body.");
  }
  if (/<!--[\s\S]*?-->/.test(content)) warnings.push("HTML comments are present in the body.");
  const postPath = `/blog/${slug.trim()}`.toLocaleLowerCase();
  const linksToCurrentPost = [...content.matchAll(/\]\(([^)]+)\)/g)].some(([, href]) => {
    try {
      const pathname = new URL(href, "https://portfolio.invalid").pathname.replace(/\/+$/, "").toLocaleLowerCase();
      return pathname === postPath;
    } catch {
      return false;
    }
  });
  if (slug.trim() && linksToCurrentPost) {
    warnings.push("A link appears to point to this post’s own URL.");
  }
  if (/[.!?:;,…]$/.test(title.trim())) warnings.push("The title ends with punctuation.");
  return warnings;
}

export function BlogPostForm({
  post,
  onSave,
  onCancel,
}: {
  post: BlogPost | null; // null = creating new. Must be the FULL post (with content), not a list summary.
  onSave: (input: BlogPostInput) => Promise<void>;
  onCancel: () => void;
}) {
  const [prevPost, setPrevPost] = useState(post);
  const [input, setInput] = useState<BlogPostInput>(() =>
    post
      ? {
          title: post.title,
          slug: post.slug,
          content: post.content,
          summary: post.summary ?? "",
          cover_image_id: post.cover_image_id,
          published: post.published,
          project_id: post.project_id,
        }
      : EMPTY_POST_INPUT
  );
  const [slugTouched, setSlugTouched] = useState(() => Boolean(post));
  const [view, setView] = useState<ViewMode>("split");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectSelection, setProjectSelection] = useState("");
  const [projectSelectionInvalid, setProjectSelectionInvalid] = useState(false);

  useEffect(() => { listProjects().then(setProjects).catch(() => setProjects([])); }, []);

  if (post !== prevPost) {
    setPrevPost(post);
    setInput(
      post
        ? {
            title: post.title,
            slug: post.slug,
            content: post.content,
            summary: post.summary ?? "",
            cover_image_id: post.cover_image_id,
            published: post.published,
            project_id: post.project_id,
          }
        : EMPTY_POST_INPUT
    );
    setSlugTouched(Boolean(post));
  }

  useEffect(() => {
    const linked = projects.find((project) => project.id === input.project_id);
    setProjectSelection(linked ? `${linked.title} — ${linked.slug}${linked.published ? "" : " (hidden)"}` : "");
  }, [projects, input.project_id]);

  function set<K extends keyof BlogPostInput>(key: K, value: BlogPostInput[K]) {
    setInput((prev) => ({ ...prev, [key]: value }));
  }

  function handleTitleChange(title: string) {
    set("title", title);
    if (!slugTouched) set("slug", slugify(title));
  }

  async function handleSubmit(published?: boolean) {
    setError(null);
    if (projectSelectionInvalid) {
      setError("Choose an existing project or clear the project field.");
      return;
    }
    setWarnings(getContentWarnings(input.title, input.slug, input.content));
    setSaving(true);
    try {
      await onSave(published === undefined ? input : { ...input, published });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-[var(--admin-bg)]">
      <div className="border-b border-[var(--admin-border)] px-6 py-4">
        <div className="flex items-start justify-between gap-6">
          <div className="flex-1 space-y-3">
            <input
              value={input.title}
              onChange={(e) => handleTitleChange(e.target.value)}
              placeholder="Post title"
              autoFocus
              className="min-h-12 w-full bg-transparent py-2 font-mono text-2xl text-[var(--admin-text)] outline-none placeholder:text-[var(--admin-text-faint)]"
            />
            <div className="flex flex-wrap items-center gap-4 font-mono text-[10px] tracking-[0.1em] text-[var(--admin-text-muted)]">
              <MiniField label="SLUG">
                <input
                  value={input.slug}
                  readOnly={Boolean(post?.slug_locked)}
                  onChange={(e) => {
                    setSlugTouched(true);
                    set("slug", e.target.value);
                  }}
                  className="min-h-10 w-64 rounded border border-[var(--admin-border)] bg-[var(--admin-bg)] px-3 py-2 text-sm text-[var(--admin-text)] outline-none read-only:opacity-60"
                />
              </MiniField>
              <MiniField label="ABOUT PROJECT (OPTIONAL)">
                <input
                  list="blog-project-options"
                  value={projectSelection}
                  placeholder="None"
                  onChange={(event) => {
                    const value = event.target.value;
                    setProjectSelection(value);
                    if (!value.trim()) { setProjectSelectionInvalid(false); set("project_id", null); return; }
                    const found = projects.find((project) => `${project.title} — ${project.slug}${project.published ? "" : " (hidden)"}` === value);
                    setProjectSelectionInvalid(!found);
                    if (found) set("project_id", found.id);
                  }}
                  className="w-64 bg-transparent text-[var(--admin-text)] outline-none"
                />
                <datalist id="blog-project-options"><option value="">None</option>{projects.map((project) => <option key={project.id} value={`${project.title} — ${project.slug}${project.published ? "" : " (hidden)"}`} />)}</datalist>
              </MiniField>
              <div className="min-w-64"><MediaPicker label="COVER IMAGE" value={input.cover_image_id} onChange={(id) => set("cover_image_id", id)} /></div>
              <MiniField label="STATUS">
                <span className={input.published ? "text-[var(--admin-accent)]" : "text-[var(--admin-text)]"}>
                  {input.published ? "published" : "draft"}
                </span>
              </MiniField>
            </div>
          </div>

          <button onClick={onCancel} className="font-mono text-xs text-[var(--admin-text-muted)] hover:text-[var(--admin-text)]">
            ESC ✕
          </button>
        </div>
      </div>

      <div className="flex items-center gap-1 border-b border-[var(--admin-border)] px-6 py-2">
        {(["edit", "split", "preview"] as ViewMode[]).map((mode) => (
          <button
            key={mode}
            onClick={() => setView(mode)}
            className={`rounded px-3 py-1 font-mono text-[10px] tracking-[0.15em] ${
              view === mode ? "bg-[var(--admin-border)] text-[var(--admin-accent)]" : "text-[var(--admin-text-muted)] hover:text-[var(--admin-text)]"
            }`}
          >
            {mode.toUpperCase()}
          </button>
        ))}
      </div>

      <div className="flex flex-1 overflow-hidden">
        {(view === "edit" || view === "split") && (
          <div className={`flex h-full min-h-0 flex-col ${view === "split" ? "w-1/2 border-r border-[var(--admin-border)]" : "w-full"}`}>
          <label className="border-b border-[var(--admin-border)] px-6 py-3">
            <span className="mb-1 block font-mono text-[10px] tracking-[0.1em] text-[var(--admin-text-muted)]">SUMMARY (OPTIONAL, MAX 320 CHARACTERS)</span>
            <textarea value={input.summary ?? ""} maxLength={320} onChange={(e) => set("summary", e.target.value || null)} rows={2} className="w-full resize-y bg-transparent font-sans text-sm text-[var(--admin-text)] outline-none placeholder:text-[var(--admin-text-faint)]" placeholder="Short excerpt for the writing list…" />
          </label>
          <textarea
            value={input.content}
            onChange={(e) => set("content", e.target.value)}
            placeholder="Write in markdown…"
            className="min-h-0 flex-1 resize-none overflow-y-auto bg-[var(--admin-bg)] p-6 font-mono text-sm leading-relaxed text-[var(--admin-text)] outline-none placeholder:text-[var(--admin-text-faint)]"
          />
          </div>
        )}
        {(view === "preview" || view === "split") && (
          <div className={`h-full overflow-y-auto p-6 ${view === "split" ? "w-1/2" : "w-full"}`}>
            <article className="prose-console max-w-none">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {input.content || "*Nothing to preview yet.*"}
              </ReactMarkdown>
            </article>
          </div>
        )}
      </div>

      <style>{`
        .prose-console { font-family: ui-monospace, "SF Mono", monospace; font-size: 0.875rem; line-height: 1.7; color: var(--admin-text); }
        .prose-console h1, .prose-console h2, .prose-console h3 { color: var(--admin-text); font-weight: 600; margin-top: 1.5em; margin-bottom: 0.5em; letter-spacing: 0.02em; }
        .prose-console h1 { font-size: 1.4rem; }
        .prose-console h2 { font-size: 1.15rem; }
        .prose-console h3 { font-size: 1rem; }
        .prose-console p { margin: 0.75em 0; }
        .prose-console a { color: var(--admin-accent); text-decoration: underline; }
        .prose-console code { background: var(--admin-surface); border: 1px solid var(--admin-border); border-radius: 3px; padding: 0.1em 0.4em; font-size: 0.85em; }
        .prose-console pre { background: var(--admin-surface); border: 1px solid var(--admin-border); border-radius: 4px; padding: 1em; overflow-x: auto; }
        .prose-console pre code { background: none; border: none; padding: 0; }
        .prose-console blockquote { border-left: 2px solid var(--admin-accent); padding-left: 1em; color: var(--admin-text-muted); margin: 1em 0; }
        .prose-console ul, .prose-console ol { padding-left: 1.4em; margin: 0.75em 0; }
        .prose-console table { border-collapse: collapse; width: 100%; margin: 1em 0; }
        .prose-console th, .prose-console td { border: 1px solid var(--admin-border); padding: 0.4em 0.6em; text-align: left; }
        .prose-console th { color: var(--admin-text-muted); font-weight: 500; }
        .prose-console hr { border: none; border-top: 1px solid var(--admin-border); margin: 1.5em 0; }
      `}</style>

      <div className="flex items-center justify-between border-t border-[var(--admin-border)] px-6 py-3">
        <div className="min-w-0 flex-1 pr-4" aria-live="polite">
        {error ? <p className="font-mono text-xs text-[var(--admin-danger)]">{error}</p> : warnings.length > 0 ? (
          <ul className="space-y-1 font-mono text-[10px] text-amber-400">{warnings.map((warning) => <li key={warning}>Warning: {warning}</li>)}</ul>
        ) : (
          <span className="font-mono text-[10px] text-[var(--admin-text-faint)]">
            {input.content.trim().split(/\s+/).filter(Boolean).length} words
          </span>
        )}
        </div>
        <div className="flex gap-3">
          <button
            onClick={onCancel}
            className="rounded border border-[var(--admin-border-strong)] px-4 py-2 font-mono text-xs tracking-[0.1em] text-[var(--admin-text-muted)] hover:text-[var(--admin-text)]"
          >
            CANCEL
          </button>
          <button
            onClick={() => handleSubmit(false)}
            disabled={saving || !input.title || !input.slug}
            className="rounded border border-[var(--admin-border-strong)] px-4 py-2 font-mono text-xs tracking-[0.1em] text-[var(--admin-text)] hover:border-[var(--admin-accent)] disabled:cursor-not-allowed disabled:opacity-40"
          >
            SAVE DRAFT
          </button>
          <button
            onClick={() => handleSubmit(true)}
            disabled={saving || !input.title || !input.slug}
            className="rounded bg-[var(--admin-accent)] px-4 py-2 font-mono text-xs font-semibold tracking-[0.1em] text-[var(--admin-bg)] hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {saving ? "SAVING…" : "PUBLISH"}
          </button>
        </div>
      </div>
    </div>
  );
}

function MiniField({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <span className="flex items-center gap-1.5">
      <span className="text-[var(--admin-text-faint)]">{label}</span>
      {children}
    </span>
  );
}

