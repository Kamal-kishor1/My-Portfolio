// List endpoint (GET /admin/blog-posts/) returns BlogPostListItem on the
// backend, which may be a thinner shape than BlogPostOut (single-item
// GET). If content isn't in the list response, BlogTab fetches the full
// post by id before opening the editor — see fetchPostForEdit below.

export interface BlogPostSummary {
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
}

export interface BlogPost extends BlogPostSummary {
  content: string; // markdown
  cover_image_id: number | null;
  project_id: number | null;
  slug_locked: boolean;
  related_project: { title: string; slug: string } | null;
}

export interface BlogPostInput {
  title: string;
  slug: string;
  content: string;
  summary: string | null;
  cover_image_id: number | null;
  published: boolean;
  project_id: number | null;
}

export const EMPTY_POST_INPUT: BlogPostInput = {
  title: "",
  slug: "",
  content: "",
  summary: "",
  cover_image_id: null,
  published: false,
  project_id: null,
};
