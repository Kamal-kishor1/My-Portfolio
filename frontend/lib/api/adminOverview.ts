import { apiFetch } from "./client";
import type { Project } from "@/types/project";
import type { AdminAuditLog } from "./auditLogs";

export type AdminOverview = {
  counts: {
    projects: number; published_projects: number; posts: number; published_posts: number;
    messages: number; unread_messages: number; media: number; resume_entries: number; seo_entries: number;
  };
  recent_projects: Project[];
  activity: AdminAuditLog[];
};

export async function getAdminOverview(): Promise<AdminOverview> {
  const response = await apiFetch("/api/admin/overview/");
  if (!response.ok) throw new Error("Failed to load dashboard data.");
  return response.json();
}
