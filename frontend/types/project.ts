export interface ProjectMetric {
  label: string;
  value: string | null;
  baseline: string | null;
  test_conditions: string | null;
}

export interface ProjectGalleryImage {
  url: string;
  alt_text: string;
}

export interface ProjectRelatedPost { title: string; slug: string }

export interface ProjectDetail extends Project {
  related_posts: ProjectRelatedPost[];
}

export interface Project {
  id: number;
  title: string;
  slug: string;
  summary: string | null;
  description: string | null;
  tech_stack: string[] | null;
  repo_url: string | null;
  live_url: string | null;
  cover_image_id: number | null;
  cover_image_url: string | null; // server-computed from cover_image_id, read-only
  featured: boolean;
  published: boolean;
  sort_order: number;
  slug_locked?: boolean;
  related_post_count?: number;
  problem: string | null;
  my_role: string | null;
  architecture_notes: string | null;
  tenant_isolation_test: string | null;
  challenges: string | null;
  outcomes: string | null;
  metrics: ProjectMetric[] | null;
  gallery: ProjectGalleryImage[] | null;
  demo_url: string | null;
  deployment_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectInput {
  title: string;
  slug: string;
  summary: string | null;
  description: string | null;
  tech_stack: string[] | null;
  repo_url: string | null;
  live_url: string | null;
  cover_image_id: number | null;
  featured: boolean;
  published: boolean;
  problem: string | null;
  my_role: string | null;
  architecture_notes: string | null;
  tenant_isolation_test: string | null;
  challenges: string | null;
  outcomes: string | null;
  metrics: ProjectMetric[] | null;
  gallery: ProjectGalleryImage[] | null;
  demo_url: string | null;
  deployment_url: string | null;
}

export const EMPTY_PROJECT_INPUT: ProjectInput = {
  title: "",
  slug: "",
  summary: null,
  description: null,
  tech_stack: null,
  repo_url: null,
  live_url: null,
  cover_image_id: null,
  featured: false,
  published: false,
  problem: null,
  my_role: null,
  architecture_notes: null,
  tenant_isolation_test: null,
  challenges: null,
  outcomes: null,
  metrics: null,
  gallery: null,
  demo_url: null,
  deployment_url: null,
};
