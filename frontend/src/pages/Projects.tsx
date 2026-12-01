import { useEffect, useState } from "react";
import { getProjects, type Project } from "../../lib/api";
import ProjectCard from "../../components/ProjectCard";
import PageMeta from "../PageMeta";
import PageSkeleton from "../../components/PageSkeleton";

export default function Projects() {
  const [items, setItems] = useState<Project[]>([]);
  const [loaded, setLoaded] = useState(false);
  useEffect(() => { getProjects().then(setItems).catch(() => setItems([])).finally(() => setLoaded(true)); }, []);
  const rest = items.slice(1);
  return <>
    <PageMeta title="Projects — Kamal Kishor" description="Selected software, machine learning, computer vision, and embedded systems projects." />
    <div className="mx-auto max-w-5xl px-6 py-20">
      <p className="mb-2 font-mono text-sm text-[var(--color-status-live)]">Selected work</p>
      <h1 className="mb-1 font-mono text-3xl font-semibold">Projects</h1>
      <p className="mb-14 max-w-lg text-[var(--color-text-muted)]">A selection of projects exploring backend engineering, machine learning, computer vision, and connected systems.</p>
      {!loaded ? <PageSkeleton rows={3} /> : items.length ? <>
        <div className="mb-10"><ProjectCard project={items[0]} featured /></div>
        {rest.length > 0 && <div className="grid gap-6 sm:grid-cols-2">{rest.map((project, index) => <div key={project.id} className={rest.length % 2 === 1 && index === rest.length - 1 ? "sm:col-span-2" : ""}><ProjectCard project={project} /></div>)}</div>}
      </> : <p className="font-mono text-sm text-[var(--color-text-muted)]">Project details are being prepared.</p>}
    </div>
  </>;
}
