import { apiFetch } from "./client";
import { API_PREFIX } from "./config";

const BASE = `${API_PREFIX}/admin/site-settings`;

export type HeroTextColor = "text" | "muted" | "accent";

export const DEFAULT_HOMEPAGE_CONTENT = {
  hero_eyebrow: "Software Engineer · Backend · AI/ML",
  hero_title_line_1: "I build useful software.",
  hero_title_line_2: "From dependable APIs",
  hero_title_line_3: "to intelligent applications.",
  hero_title_line_1_color: "text",
  hero_title_line_2_color: "muted",
  hero_title_line_3_color: "accent",
  hero_summary: "I'm Kamal Kishor, a software engineer with experience developing backend services and React interfaces for a multi-tenant learning platform. I enjoy solving practical problems across software, computer vision, machine learning, and connected devices—from a well-designed API to a resilient LoRa mesh network.",
  hero_proof_point: "Telite Systems internship · FastAPI · PostgreSQL · React · AWS EC2",
} as const;

export type HomepageContentSettings = {
  hero_eyebrow: string;
  hero_title_line_1: string;
  hero_title_line_2: string;
  hero_title_line_3: string;
  hero_title_line_1_color: HeroTextColor;
  hero_title_line_2_color: HeroTextColor;
  hero_title_line_3_color: HeroTextColor;
  hero_summary: string;
  hero_proof_point: string;
};

export type AdminSiteSettings = {
  contact_email: string | null;
  linkedin_url: string | null;
  github_url: string | null;
  open_to_work_enabled: boolean;
  open_to_work_text: string;
  resume_pdf_media_id: number | null;
  resume_available: boolean;
} & HomepageContentSettings;

export type AdminSiteSettingsUpdate = Omit<AdminSiteSettings, "resume_available">;

export async function getAdminSiteSettings(): Promise<AdminSiteSettings> {
  const response = await apiFetch(`${BASE}/`);
  if (!response.ok) throw new Error(`Failed to load site settings (${response.status})`);
  return response.json();
}

export async function saveAdminSiteSettings(input: AdminSiteSettingsUpdate): Promise<AdminSiteSettings> {
  const response = await apiFetch(`${BASE}/`, { method: "PUT", body: JSON.stringify(input) });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Failed to save site settings (${response.status})`);
  }
  return response.json();
}
