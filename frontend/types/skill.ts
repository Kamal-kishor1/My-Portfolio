export interface SkillItem {
  id: number;
  category_id: number;
  name: string;
  sort_order: number;
}

export interface SkillCategory {
  id: number;
  title: string;
  sort_order: number;
  skills: SkillItem[];
}
