export interface SkillItem {
  id: number;
  category_id: number;
  name: string;
  sort_order: number;
  level: "strong" | "basic" | null;
}

export interface SkillCategory {
  id: number;
  title: string;
  sort_order: number;
  skills: SkillItem[];
}
