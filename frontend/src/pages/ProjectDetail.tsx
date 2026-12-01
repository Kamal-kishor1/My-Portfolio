import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getProject } from "../../lib/api";
import type { ProjectDetail as ProjectDetailType } from "../../types/project";
import PageMeta from "../PageMeta";
import PageSkeleton from "../../components/PageSkeleton";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="border-t border-[var(--color-border)] py-8"><h2 className="mb-4 font-mono text-sm uppercase tracking-widest">{title}</h2>{children}</section>;
}

export default function ProjectDetail() {
  const { slug = "" } = useParams();
  const [project, setProject] = useState<ProjectDetailType | null>(null);
  const [missing, setMissing] = useState(false);
  useEffect(() => {
    let active = true;
    setProject(null);
    setMissing(false);
    getProject(slug).then((value) => { if (active) setProject(value); }).catch(() => { if (active) setMissing(true); });
    return () => { active = false; };
  }, [slug]);

  if (missing) return <main className="mx-auto max-w-5xl px-6 py-20"><h1 className="font-mono text-3xl font-semibold">Project not found</h1><Link to="/projects" className="mt-6 inline-block text-[var(--color-accent)]">← Back to projects</Link></main>;
  if (!project) return <main className="mx-auto max-w-5xl space-y-8 px-6 py-16"><PageSkeleton rows={1} /><PageSkeleton rows={4} /></main>;
  const description = project.summary || project.description || `${project.title} — project details and implementation notes.`;
  const priorityProject = ["enterprise-agentic-rag-platform", "multi-tenant-learning-platform"].includes(project.slug);
  const builtFields = [project.problem, project.my_role, project.architecture_notes, project.challenges, project.outcomes, project.tenant_isolation_test];
  const builtDetails = priorityProject || builtFields.some(Boolean);
  const measured = project.metrics?.length ? project.metrics : [];

  return <>
    <PageMeta title={`${project.title} — Kamal Kishor`} description={description} ogImageUrl={project.cover_image_url} ogImageAlt={project.title} />
    <main className="mx-auto max-w-5xl px-6 py-12 sm:py-16">
      <Link to="/projects" className="mb-8 inline-block font-mono text-sm text-[var(--color-accent)] hover:underline">← Back to projects</Link>
      <header className="mb-10 max-w-3xl">
        <p className="mb-3 font-mono text-xs uppercase tracking-widest text-[var(--color-text-muted)]">Project</p>
        <h1 className="break-words font-mono text-3xl font-semibold leading-tight sm:text-4xl">{project.title}</h1>
        {project.summary && <p className="mt-5 text-lg leading-relaxed text-[var(--color-text-muted)]">{project.summary}</p>}
      </header>
      {project.cover_image_url && <div className="mb-10 aspect-[16/9] overflow-hidden rounded-xl border border-[var(--color-border)]"><img src={project.cover_image_url} alt="" className="h-full w-full object-cover" /></div>}
      {project.description && <section className="mb-10 max-w-3xl whitespace-pre-line text-base leading-relaxed text-[var(--color-text-muted)]"><h2 className="mb-4 font-mono text-sm uppercase tracking-widest text-[var(--color-text)]">Overview</h2>{project.description}</section>}
      {project.tech_stack?.length ? <div className="mb-10 flex flex-wrap gap-2">{project.tech_stack.map((item) => <span key={item} className="rounded-full border border-[var(--color-border)] px-3 py-1 font-mono text-xs text-[var(--color-text-muted)]">{item}</span>)}</div> : null}
      {builtDetails && <Section title="What I built">
        <div className="space-y-5 text-sm leading-relaxed text-[var(--color-text-muted)]">
          {!builtFields.some(Boolean) && <p>Project details have not been provided yet.</p>}
          {project.problem && <div><h3 className="mb-1 font-semibold text-[var(--color-text)]">Problem</h3><p className="whitespace-pre-line">{project.problem}</p></div>}
          {project.my_role && <div><h3 className="mb-1 font-semibold text-[var(--color-text)]">My role</h3><p className="whitespace-pre-line">{project.my_role}</p></div>}
          {project.architecture_notes && <div><h3 className="mb-1 font-semibold text-[var(--color-text)]">Architecture and decisions</h3><p className="whitespace-pre-line">{project.architecture_notes}</p></div>}
          {project.tenant_isolation_test && <div><h3 className="mb-1 font-semibold text-[var(--color-text)]">Tenant-isolation test</h3><p className="whitespace-pre-line">{project.tenant_isolation_test}</p></div>}
          {project.challenges && <div><h3 className="mb-1 font-semibold text-[var(--color-text)]">Challenges</h3><p className="whitespace-pre-line">{project.challenges}</p></div>}
          {project.outcomes && <div><h3 className="mb-1 font-semibold text-[var(--color-text)]">Outcomes</h3><p className="whitespace-pre-line">{project.outcomes}</p></div>}
        </div>
      </Section>}
      {(measured.length > 0 || priorityProject) && <Section title="How I measured it">
        {measured.length > 0 ? <div className="grid gap-4 sm:grid-cols-2">{measured.map((metric, index) => <article key={`${metric.label}-${index}`} className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-5"><h3 className="font-semibold">{metric.label}</h3>{metric.value && <p className="mt-2 text-[var(--color-accent)]">Value: {metric.value}</p>}{metric.baseline && <p className="mt-1 text-sm text-[var(--color-text-muted)]">Baseline: {metric.baseline}</p>}{metric.test_conditions && <p className="mt-2 text-sm leading-relaxed text-[var(--color-text-muted)]">Test conditions: {metric.test_conditions}</p>}</article>)}</div> : <p className="text-sm text-[var(--color-text-muted)]">Metrics, baselines, and test conditions have not been provided yet.</p>}
      </Section>}
      {project.gallery?.length ? <Section title="Gallery"><div className="grid gap-4 sm:grid-cols-2">{project.gallery.map((image, index) => <img key={`${image.url}-${index}`} src={image.url} alt={image.alt_text} className="w-full rounded-lg border border-[var(--color-border)]" />)}</div></Section> : null}
      {(project.repo_url || project.live_url || project.demo_url || project.deployment_url) && <Section title="Links"><div className="flex flex-wrap gap-4 font-mono text-sm">{project.repo_url && <a href={project.repo_url} target="_blank" rel="noopener noreferrer" className="text-[var(--color-accent)] hover:underline">Repository ↗</a>}{project.live_url && <a href={project.live_url} target="_blank" rel="noopener noreferrer" className="text-[var(--color-accent)] hover:underline">Live project ↗</a>}{project.demo_url && <a href={project.demo_url} target="_blank" rel="noopener noreferrer" className="text-[var(--color-accent)] hover:underline">Demo ↗</a>}{project.deployment_url && <a href={project.deployment_url} target="_blank" rel="noopener noreferrer" className="text-[var(--color-accent)] hover:underline">Deployment ↗</a>}</div></Section>}
      {project.related_posts.length > 0 && <Section title="Related writing"><ul className="space-y-3">{project.related_posts.map((post) => <li key={post.slug}><Link to={`/blog/${post.slug}`} className="text-[var(--color-accent)] hover:underline">{post.title} →</Link></li>)}</ul></Section>}
    </main>
  </>;
}
