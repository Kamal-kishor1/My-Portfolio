import { apiFetch } from "./client";
import { API_PREFIX } from "./config";

export interface AdminAuditLog { id: number; actor_user_id: number | null; actor_email: string | null; action: string; entity_type: string; entity_id: string; created_at: string }
export async function listAuditLogs(limit = 8): Promise<AdminAuditLog[]> {
  const res = await apiFetch(`${API_PREFIX}/admin/audit-logs/?limit=${limit}`);
  if (!res.ok) throw new Error(`Failed to load audit log (${res.status})`);
  return res.json();
}
