import { apiFetch } from "./client";
import { API_PREFIX } from "./config";
import type { SkillCategory, SkillItem } from "@/types/skill";

const BASE = `${API_PREFIX}/admin/skills`;

export async function listSkills(): Promise<SkillCategory[]> {
  const res = await apiFetch(`${BASE}/`);
  if (!res.ok) throw new Error(`Failed to load skills (${res.status})`);
  return res.json();
}

export async function createSkill(category_id: number, name: string): Promise<SkillItem> {
  const res = await apiFetch(`${BASE}/`, { method: "POST", body: JSON.stringify({ category_id, name }) });
  if (!res.ok) throw new Error(`Failed to create skill (${res.status})`);
  return res.json();
}

export async function updateSkillLevel(id: number, level: SkillItem["level"]): Promise<SkillItem> {
  const res = await apiFetch(`${BASE}/${id}`, { method: "PATCH", body: JSON.stringify({ level }) });
  if (!res.ok) throw new Error(`Failed to update skill (${res.status})`);
  return res.json();
}

export async function deleteSkill(id: number): Promise<void> {
  const res = await apiFetch(`${BASE}/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`Failed to delete skill (${res.status})`);
}

export async function reorderSkills(categories: SkillCategory[]): Promise<void> {
  const payload = { category_ids: categories.map((category) => category.id), categories: categories.map((category) => ({ category_id: category.id, skill_ids: category.skills.map((skill) => skill.id) })) };
  const res = await apiFetch(`${BASE}/reorder`, { method: "POST", body: JSON.stringify(payload) });
  if (!res.ok) throw new Error(`Failed to save skill order (${res.status})`);
}
