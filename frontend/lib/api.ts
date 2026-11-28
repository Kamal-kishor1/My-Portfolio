import { apiFetch as requestApi } from "./api/client";
import type { Project, ProjectDetail } from "@/types/project";
import type { SkillCategory } from "@/types/skill";
import type { HomepageContentSettings } from "./api/siteSettings";

export type { Project, ProjectDetail } from "@/types/project";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

export type BlogPostListItem = {
  id: number;
  title: string;
  slug: string;
  summary: string | null;
  tags: string[];
  reading_time_minutes: number;
  cover_image_url: string | null;
  cover_image_alt_text: string | null;
  published_at: string | null;
  published: boolean;
  created_at: string;
  updated_at: string;
};

export type BlogPost = BlogPostListItem & {
  content: string;
  cover_image_id: number | null;
  project_id: number | null;
  slug_locked: boolean;
  related_project: { title: string; slug: string } | null;
};

export type ResumeEntry = {
  id: number;
  type: "experience" | "education" | "skill";
  title: string;
  organization: string | null;
  description: string | null;
  start_date: string | null;
  end_date: string | null;
  sort_order: number;
};

export type HomepagePhoto = {
  url: string;
  alt_text: string;
};

export type PublicSiteSettings = {
  contact_email: string | null;
  linkedin_url: string | null;
  github_url: string | null;
  open_to_work_enabled: boolean;
  open_to_work_text: string;
  resume_available: boolean;
} & HomepageContentSettings;

async function apiFetch<T>(path: string, revalidateSeconds = 60): Promise<T> {
  void revalidateSeconds;
  const res = await requestApi(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`API error ${res.status} on ${path}`);
  return res.json();
}

export function getProjects(): Promise<Project[]> {
  return apiFetch<Project[]>("/api/projects/");
}

export function getProject(slug: string): Promise<ProjectDetail> {
  return apiFetch<ProjectDetail>(`/api/projects/${encodeURIComponent(slug)}`);
}

export function getSkills(): Promise<SkillCategory[]> {
  return apiFetch<SkillCategory[]>("/api/skills/");
}

export function getBlogPosts(): Promise<BlogPostListItem[]> {
  return apiFetch<BlogPostListItem[]>("/api/blog-posts/");
}

export function getBlogPost(slug: string): Promise<BlogPost> {
  return apiFetch<BlogPost>(`/api/blog-posts/${slug}`);
}

export function getResume(): Promise<ResumeEntry[]> {
  return apiFetch<ResumeEntry[]>("/api/resume/");
}

export function getHomepagePhoto(): Promise<HomepagePhoto | null> {
  return apiFetch<HomepagePhoto | null>("/api/site/homepage-photo");
}

export function getSiteSettings(): Promise<PublicSiteSettings> {
  return apiFetch<PublicSiteSettings>("/api/site-settings");
}

export function getResumeDownloadUrl(): string {
  return `${API_BASE}/api/resume/download`;
}

export function getResumePreviewUrl(): string {
  return `${API_BASE}/api/resume/preview`;
}

export async function getHealth(): Promise<{ status: string; database?: string; checked_at?: string } | null> {
  try {
    const res = await requestApi(`${API_BASE}/health`);
    return res.json();
  } catch {
    return null;
  }
}

export async function submitContactMessage(payload: {
  name: string;
  email: string;
  message: string;
  website: string;
}): Promise<{ status: string; id: number | null }> {
  const res = await requestApi(`${API_BASE}/api/contact/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error("Failed to send message");
  }
  return res.json();
}
