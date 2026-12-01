import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getBlogPosts, getHomepagePhoto, getProjects, getResumeDownloadUrl, getSiteSettings, type BlogPostListItem, type HomepagePhoto, type Project } from "../../lib/api";
import ProjectCard from "../../components/ProjectCard";
import PageMeta from "../PageMeta";
import { DEFAULT_HOMEPAGE_CONTENT, type HomepageContentSettings, type HeroTextColor } from "../../lib/api/siteSettings";
import PageSkeleton from "../../components/PageSkeleton";

const HERO_COLOR_CLASSES: Record<HeroTextColor, string> = {
  text: "text-[var(--color-text)]",
  muted: "text-[var(--color-text-muted)]",
  accent: "text-[var(--color-accent)]",
};

function HomeNoteCard({ post, featured = false }: { post: BlogPostListItem; featured?: boolean }) {
  return <Link to={`/blog/${post.slug}`} className="group flex h-full flex-col rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-6 transition-colors hover:border-[var(--color-accent)]">
    <h3 className={`font-medium leading-snug transition-colors group-hover:text-[var(--color-accent)] ${featured ? "text-xl sm:text-2xl" : "text-lg"}`}>{post.title}</h3>
    {post.summary && <p className="mt-3 line-clamp-2 text-sm leading-relaxed text-[var(--color-text-muted)]">{post.summary}</p>}
    <div className="mt-4 flex flex-wrap items-center gap-2">
      <span className="font-mono text-xs text-[var(--color-text-muted)]">{post.reading_time_minutes} min read</span>
      {post.tags.map((tag) => <span key={tag} className="rounded border border-[var(--color-border)] px-2 py-0.5 font-mono text-[10px] text-[var(--color-text-muted)]">{tag}</span>)}
    </div>
  </Link>;
}

export default function Home() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [posts, setPosts] = useState<BlogPostListItem[]>([]);
  const [photo, setPhoto] = useState<HomepagePhoto | null>(null);
  const [photoUnavailable, setPhotoUnavailable] = useState(false);
  const [openToWork, setOpenToWork] = useState({ enabled: true, text: "Open to work · Backend / AI-ML Engineer · India" });
  const [homeContent, setHomeContent] = useState<HomepageContentSettings>(DEFAULT_HOMEPAGE_CONTENT);
  const [resumeAvailable, setResumeAvailable] = useState(false);
  const [projectsLoaded, setProjectsLoaded] = useState(false);
  const [postsLoaded, setPostsLoaded] = useState(false);
  useEffect(() => {
    getProjects().then(setProjects).catch(() => setProjects([])).finally(() => setProjectsLoaded(true));
    getBlogPosts().then(setPosts).catch(() => setPosts([])).finally(() => setPostsLoaded(true));
    getHomepagePhoto().then((image) => { setPhoto(image); setPhotoUnavailable(false); }).catch(() => setPhoto(null));
    getSiteSettings().then((settings) => {
      setOpenToWork({ enabled: settings.open_to_work_enabled, text: settings.open_to_work_text || "Open to work · Backend / AI-ML Engineer · India" });
      setHomeContent(settings);
      setResumeAvailable(settings.resume_available);
    }).catch(() => undefined);
  }, []);
  const featured = projects.filter((project) => project.featured).slice(0, 3);
  const latestPosts = posts.slice(0, 3);

  return <>
    <PageMeta title="Kamal Kishor | Software Engineer" description="Software engineer focused on backend systems, practical AI, and reliable applications. Explore my work, experience, and technical interests." />
    <div className="mx-auto max-w-5xl px-4 max-[280px]:px-3 sm:px-6">
      <section className="grid min-w-0 grid-cols-[minmax(0,1fr)] items-center gap-8 border-b border-[var(--color-border)] pb-14 pt-10 md:grid-cols-[minmax(0,1fr)_280px] md:gap-10 md:pb-20 md:pt-20 lg:grid-cols-[minmax(0,1fr)_320px] lg:gap-16">
        <div className="min-w-0">
          <p className="mb-4 font-mono text-sm text-[var(--color-text-muted)] md:mb-5">{homeContent.hero_eyebrow}</p>
          <div
            className="grid transition-[grid-template-rows,opacity,padding-bottom] duration-300 motion-reduce:transition-none"
            style={{ gridTemplateRows: openToWork.enabled ? "1fr" : "0fr", opacity: openToWork.enabled ? 1 : 0, paddingBottom: openToWork.enabled ? "1rem" : 0 }}
            aria-hidden={!openToWork.enabled}
          >
            <div className="min-h-0 overflow-hidden">
              <p className="inline-flex max-w-full items-start gap-2 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-1.5 font-mono text-xs leading-relaxed text-[var(--color-text)]">
                <span aria-hidden="true" className="mt-[0.35rem] h-2 w-2 shrink-0 rounded-full bg-[var(--color-status-live)]" />
                <span className="min-w-0">{openToWork.text}</span>
              </p>
            </div>
          </div>
          <h1 className="break-words text-[clamp(1.75rem,7.2vw,2.125rem)] font-semibold leading-[1.12] tracking-tight sm:text-5xl sm:leading-tight"><span className={HERO_COLOR_CLASSES[homeContent.hero_title_line_1_color]}>{homeContent.hero_title_line_1}</span><br/><span className={HERO_COLOR_CLASSES[homeContent.hero_title_line_2_color]}>{homeContent.hero_title_line_2}</span><br/><span className={HERO_COLOR_CLASSES[homeContent.hero_title_line_3_color]}>{homeContent.hero_title_line_3}</span></h1>
          <p className="mt-4 max-w-xl text-[0.9375rem] leading-relaxed text-[var(--color-text-muted)] md:mt-6 md:text-base">{homeContent.hero_summary}</p>
          <p className="mt-4 border-l-2 border-[var(--color-accent)] pl-4 font-mono text-xs leading-relaxed text-[var(--color-text-muted)] md:mt-5">{homeContent.hero_proof_point}</p>
          <div className="mt-6 flex flex-wrap gap-3 font-mono text-sm md:mt-8 md:gap-4"><Link to="/projects" className="rounded-sm bg-[var(--color-accent)] px-4 py-2 font-medium text-[var(--color-bg)] transition-colors hover:opacity-90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)] max-[280px]:px-2 max-[280px]:text-xs">Explore my work</Link><Link to="/contact" className="rounded-sm border border-[var(--color-border)] px-4 py-2 transition-colors hover:border-[var(--color-accent)] max-[280px]:px-2 max-[280px]:text-xs">Contact me</Link>{resumeAvailable && <a href={getResumeDownloadUrl()} className="rounded-sm border border-[var(--color-border)] px-4 py-2 transition-colors hover:border-[var(--color-accent)] max-[280px]:px-2 max-[280px]:text-xs">Download PDF</a>}</div>
        </div>
        <div className="mx-auto w-full max-w-[280px] md:max-w-none">
          <div className="relative rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface)] p-2 shadow-xl shadow-black/10 transition-transform duration-300 hover:-translate-y-1 motion-reduce:transform-none motion-reduce:transition-none">
            <div className="aspect-[4/5] overflow-hidden rounded-xl bg-[radial-gradient(ellipse_at_50%_35%,var(--color-accent-dim),transparent_65%),linear-gradient(145deg,var(--color-surface-hover),var(--color-surface))]">
              {photo && !photoUnavailable ? <img src={photo.url} alt={photo.alt_text} onError={() => setPhotoUnavailable(true)} className="h-full w-full object-cover" /> : <div className="flex h-full items-center justify-center font-mono text-6xl font-semibold tracking-tight text-[var(--color-accent)]/60" aria-label="Portrait placeholder">KK</div>}
            </div>
            {photo && !photoUnavailable && <span className="absolute bottom-5 left-5 rounded-full border border-[var(--color-border)] bg-[var(--color-bg)]/90 px-3 py-1 font-mono text-[10px] text-[var(--color-text-muted)]">Kamal Kishor</span>}
          </div>
        </div>
      </section>
      <section className="border-b border-[var(--color-border)] py-20">
        <div className="mb-8 flex items-baseline justify-between"><h2 className="font-mono text-sm uppercase tracking-widest text-[var(--color-text-muted)]">Selected work</h2><Link to="/projects" className="font-mono text-sm text-[var(--color-accent)] hover:underline">View all &rarr;</Link></div>
        {!projectsLoaded ? <PageSkeleton rows={2} /> : featured.length > 0 ? <div className="space-y-6"><ProjectCard project={featured[0]} featured/>{featured.length > 1 && <div className={`grid gap-6 ${featured.length > 2 ? "sm:grid-cols-2" : "grid-cols-1"}`}>{featured.slice(1).map(project => <ProjectCard key={project.id} project={project}/>)}</div>}</div> : <p className="font-mono text-sm text-[var(--color-text-muted)]">no published projects yet — check back soon.</p>}
      </section>
      {postsLoaded && latestPosts.length > 0 && <section className="border-b border-[var(--color-border)] py-20">
        <div className="mb-8 flex items-baseline justify-between"><h2 className="font-mono text-sm uppercase tracking-widest text-[var(--color-text-muted)]">Notes &amp; engineering</h2><Link to="/blog" className="font-mono text-sm text-[var(--color-accent)] hover:underline">View all &rarr;</Link></div>
        <div className="space-y-6"><HomeNoteCard post={latestPosts[0]} featured/>{latestPosts.length > 1 && <div className={`grid gap-6 ${latestPosts.length > 2 ? "sm:grid-cols-2" : "grid-cols-1"}`}>{latestPosts.slice(1).map((post) => <HomeNoteCard key={post.id} post={post} />)}</div>}</div>
      </section>}
      {!postsLoaded && <section className="border-b border-[var(--color-border)] py-20"><div className="mb-8 flex items-baseline justify-between"><h2 className="font-mono text-sm uppercase tracking-widest text-[var(--color-text-muted)]">Notes &amp; engineering</h2><Link to="/blog" className="font-mono text-sm text-[var(--color-accent)] hover:underline">View all &rarr;</Link></div><PageSkeleton rows={2} /></section>}
      <section className="mb-10 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] px-6 py-10 sm:px-10">
        <p className="mb-3 font-mono text-xs uppercase tracking-widest text-[var(--color-text-muted)]">Next step</p>
        <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">Have a backend or applied AI problem to solve?</h2>
        <p className="mt-3 max-w-2xl leading-relaxed text-[var(--color-text-muted)]">I’m open to discussing engineering roles and practical projects.</p>
        <Link to="/contact" className="mt-6 inline-flex rounded-sm bg-[var(--color-accent)] px-4 py-2 font-medium text-[var(--color-bg)] transition-opacity hover:opacity-90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)]">Get in touch</Link>
      </section>
    </div>
  </>;
}
