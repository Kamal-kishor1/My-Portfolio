"use client";

import { useEffect, useMemo, useState } from "react";
import type { ResumeEntry, ResumeEntryInput } from "@/types/resumeEntry";
import type { SkillCategory } from "@/types/skill";
import { createResumeEntry, deleteResumeEntry, listResumeEntries, updateResumeEntry } from "@/lib/api/resumeEntries";
import { createSkill, deleteSkill, listSkills, reorderSkills, updateSkillLevel } from "@/lib/api/skills";
import { ResumeEntryForm } from "./resume/ResumeEntryForm";
import { ReorderHandle } from "./ReorderHandle";
import { ConfirmDialog } from "./ConfirmDialog";
import { Skeleton } from "./Skeleton";

type CategoryForm = { mode: "closed" } | { mode: "create" } | { mode: "edit"; entry: ResumeEntry };
type DeleteTarget = { kind: "category"; entry: ResumeEntry; skillCount: number } | { kind: "skill"; id: number; name: string };

function move<T>(items: T[], from: number, to: number): T[] {
  if (to < 0 || to >= items.length || from === to) return items;
  const result = [...items];
  const [item] = result.splice(from, 1);
  result.splice(to, 0, item);
  return result;
}

export function SkillsTab() {
  const [entries, setEntries] = useState<ResumeEntry[]>([]);
  const [categories, setCategories] = useState<SkillCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const [form, setForm] = useState<CategoryForm>({ mode: "closed" });
  const [deleteTarget, setDeleteTarget] = useState<DeleteTarget | null>(null);
  const [newSkill, setNewSkill] = useState<Record<number, string>>({});

  const skillEntries = useMemo(() => entries.filter((entry) => entry.type === "skill").sort((a, b) => a.sort_order - b.sort_order || a.id - b.id), [entries]);

  async function refresh() {
    setError(null);
    try {
      const [resumeEntries, skillCategories] = await Promise.all([listResumeEntries(), listSkills()]);
      setEntries(resumeEntries);
      setCategories(skillCategories);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load skills.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void refresh(); }, []);

  async function saveCategory(input: ResumeEntryInput) {
    if (form.mode === "edit") await updateResumeEntry(form.entry.id, { ...input, type: "skill" });
    else await createResumeEntry({ ...input, type: "skill" });
    setForm({ mode: "closed" });
    await refresh();
  }

  function reorderCategory(from: number, to: number) {
    if (to < 0 || to >= skillEntries.length || from === to) return;
    const ordered = move(categories, from, to).map((category, index) => ({ ...category, sort_order: index + 1 }));
    void saveSkillOrder(ordered, ordered[to].title);
  }

  async function saveSkillOrder(next: SkillCategory[], movedName: string, destination?: string) {
    const previous = categories;
    const previousEntries = entries;
    setCategories(next);
    const orderById = new Map(next.map((category, index) => [category.id, index + 1]));
    setEntries(entries.map((entry) => entry.type === "skill" ? { ...entry, sort_order: orderById.get(entry.id) ?? entry.sort_order } : entry));
    setAnnouncement(destination ? `Moved ${movedName} to ${destination}.` : `Reordered ${movedName}.`);
    setSaving(true);
    try { await reorderSkills(next); }
    catch (err) { setCategories(previous); setEntries(previousEntries); setError(err instanceof Error ? err.message : "Could not save skill order."); }
    finally { setSaving(false); }
  }

  function reorderSkill(categoryId: number, from: number, to: number) {
    const category = categories.find((item) => item.id === categoryId);
    if (!category || to < 0 || to >= category.skills.length || from === to) return;
    const ordered = move(category.skills, from, to);
    const next = categories.map((item) => item.id === categoryId ? { ...item, skills: ordered.map((skill, index) => ({ ...skill, sort_order: index })) } : item);
    void saveSkillOrder(next, ordered[to].name);
  }

  function moveSkill(skillId: number, fromCategoryId: number, toCategoryId: number) {
    if (fromCategoryId === toCategoryId) return;
    const source = categories.find((category) => category.id === fromCategoryId);
    const target = categories.find((category) => category.id === toCategoryId);
    const skill = source?.skills.find((item) => item.id === skillId);
    if (!source || !target || !skill) return;
    const next = categories.map((category) => {
      if (category.id === fromCategoryId) return { ...category, skills: category.skills.filter((item) => item.id !== skillId).map((item, index) => ({ ...item, sort_order: index })) };
      if (category.id === toCategoryId) return { ...category, skills: [...category.skills, { ...skill, category_id: toCategoryId, sort_order: category.skills.length }] };
      return category;
    });
    void saveSkillOrder(next, skill.name, target.title);
  }

  async function addSkill(categoryId: number) {
    const name = (newSkill[categoryId] ?? "").trim();
    if (!name) return;
    setError(null);
    try { await createSkill(categoryId, name); setNewSkill((previous) => ({ ...previous, [categoryId]: "" })); await refresh(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not add skill."); }
  }

  async function setSkillLevel(skillId: number, level: "strong" | "basic" | null) {
    const previous = categories;
    setCategories((current) => current.map((category) => ({ ...category, skills: category.skills.map((skill) => skill.id === skillId ? { ...skill, level } : skill) })));
    setSaving(true);
    setError(null);
    try {
      const updated = await updateSkillLevel(skillId, level);
      setCategories((current) => current.map((category) => ({ ...category, skills: category.skills.map((skill) => skill.id === skillId ? updated : skill) })));
    } catch (err) {
      setCategories(previous);
      setError(err instanceof Error ? err.message : "Could not update skill classification.");
    } finally { setSaving(false); }
  }

  async function confirmDelete() {
    if (!deleteTarget) return;
    try {
      if (deleteTarget.kind === "category") await deleteResumeEntry(deleteTarget.entry.id);
      else await deleteSkill(deleteTarget.id);
      setDeleteTarget(null);
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not delete item."); }
  }

  const title = deleteTarget?.kind === "category" ? "Delete skill category?" : "Delete skill?";
  const message = deleteTarget?.kind === "category"
    ? `This permanently deletes “${deleteTarget.entry.title}” and ${deleteTarget.skillCount} skill${deleteTarget.skillCount === 1 ? "" : "s"}. This cannot be undone.`
    : deleteTarget?.kind === "skill" ? `This permanently deletes “${deleteTarget.name}”. This cannot be undone.` : "";

  return <div>
    <div className="mb-5 flex items-center justify-between"><h1 className="font-mono text-sm tracking-[0.15em] text-[var(--admin-text)]">SKILL CATEGORIES ({skillEntries.length})</h1><button onClick={() => setForm({ mode: "create" })} className="rounded bg-[var(--admin-accent)] px-3 py-1.5 font-mono text-xs font-semibold tracking-[0.1em] text-[var(--admin-bg)]">+ NEW CATEGORY</button></div>
    {error && <p role="alert" className="mb-4 rounded border border-[var(--admin-danger)]/30 bg-[var(--admin-danger)]/10 px-3 py-2 font-mono text-xs text-[var(--admin-danger)]">{error}</p>}
    <p className="sr-only" aria-live="polite">{announcement}</p>
    {loading ? <div className="space-y-2">{[...Array(5)].map((_, index) => <Skeleton key={index} className="h-12 w-full" />)}</div> : <div className="space-y-4">{skillEntries.map((entry, index) => {
      const category = categories.find((item) => item.id === entry.id) ?? { id: entry.id, title: entry.title, sort_order: entry.sort_order, skills: [] };
      return <section key={entry.id} className="rounded border border-[var(--admin-border)] bg-[var(--admin-surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3"><ReorderHandle label={entry.title} groupId="skill-categories" index={index} count={skillEntries.length} onMove={reorderCategory} /><div><h2 className="font-mono text-xs font-semibold text-[var(--admin-text)]">{entry.title}</h2><p className="mt-1 font-mono text-[10px] text-[var(--admin-text-muted)]">{category.skills.length} skill{category.skills.length === 1 ? "" : "s"}</p></div></div>
          <div className="flex items-center gap-3"><button onClick={() => setForm({ mode: "edit", entry })} className="font-mono text-xs text-[var(--admin-text-muted)] hover:text-[var(--admin-text)]">EDIT CATEGORY</button><button onClick={() => setDeleteTarget({ kind: "category", entry, skillCount: category.skills.length })} className="font-mono text-xs text-[var(--admin-danger)]">DELETE</button></div>
        </div>
        {category.skills.length ? <ul className="mt-4 space-y-2">{category.skills.map((skill, skillIndex) => <li key={skill.id} className="flex flex-wrap items-center justify-between gap-3 rounded border border-[var(--admin-border)] px-3 py-2">
          <div className="flex items-center gap-3"><ReorderHandle label={skill.name} groupId={`skills-${category.id}`} index={skillIndex} count={category.skills.length} onMove={(from, to) => reorderSkill(category.id, from, to)} /><span className="font-mono text-xs text-[var(--admin-text)]">{skill.name}</span></div>
          <div className="flex items-center gap-3"><label className="font-mono text-xs text-[var(--admin-text-muted)]">LEVEL <select disabled={saving} aria-label={`Classify ${skill.name}`} value={skill.level ?? ""} onChange={(event) => void setSkillLevel(skill.id, event.target.value ? event.target.value as "strong" | "basic" : null)} className="ml-2 rounded border border-[var(--admin-border)] bg-[var(--admin-bg)] px-2 py-1 text-sm text-[var(--admin-text)]"><option value="">Not set</option><option value="strong">Strong</option><option value="basic">Basic</option></select></label><label className="font-mono text-xs text-[var(--admin-text-muted)]">MOVE TO <select disabled={saving} value={category.id} onChange={(event) => moveSkill(skill.id, category.id, Number(event.target.value))} className="ml-2 rounded border border-[var(--admin-border)] bg-[var(--admin-bg)] px-2 py-1 text-sm text-[var(--admin-text)]">{skillEntries.filter((item) => item.id !== category.id).map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label><button onClick={() => setDeleteTarget({ kind: "skill", id: skill.id, name: skill.name })} className="font-mono text-xs text-[var(--admin-danger)]">DELETE</button></div>
        </li>)}</ul> : <p className="mt-4 font-mono text-[10px] text-[var(--admin-text-faint)]">No visible skills. This category is hidden on the public Skills page.</p>}
        <form className="mt-4 flex max-w-md gap-2" onSubmit={(event) => { event.preventDefault(); void addSkill(category.id); }}><input value={newSkill[category.id] ?? ""} onChange={(event) => setNewSkill((previous) => ({ ...previous, [category.id]: event.target.value }))} aria-label={`Add skill to ${entry.title}`} placeholder="Add skill" className="min-w-0 flex-1 rounded border border-[var(--admin-border)] bg-[var(--admin-bg)] px-3 py-2 font-mono text-xs text-[var(--admin-text)]" /><button className="rounded border border-[var(--admin-border)] px-3 py-2 font-mono text-[10px] text-[var(--admin-text)]">ADD</button></form>
      </section>;
    })}</div>}
    {form.mode !== "closed" && <ResumeEntryForm entry={form.mode === "edit" ? form.entry : null} allowedTypes={["skill"]} defaultType="skill" onSave={saveCategory} onCancel={() => setForm({ mode: "closed" })} />}
    {deleteTarget && <ConfirmDialog title={title} message={message} onConfirm={() => void confirmDelete()} onCancel={() => setDeleteTarget(null)} />}
  </div>;
}
