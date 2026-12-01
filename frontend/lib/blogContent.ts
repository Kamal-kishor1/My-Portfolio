import { removeHtmlComments } from "./removeHtmlComments.mjs";

export function parseBlogContent(content: string): { body: string; tags: string[] } {
  let body = content;
  let tags: string[] = [];
  const frontMatter = content.match(/^---\s*\r?\n([\s\S]*?)\r?\n---\s*(?:\r?\n|$)/);
  if (frontMatter) {
    const wrappedHeading = frontMatter[1].match(/^\s{0,3}(#{1,6}\s+.+?)\s*$/m)?.[1]?.trim();
    const rawTags = frontMatter[1].match(/^tags\s*:\s*(.+)$/im)?.[1]?.trim();
    if (rawTags) {
      const values = rawTags.startsWith("[") && rawTags.endsWith("]") ? rawTags.slice(1, -1) : rawTags;
      tags = values.match(/(?:"[^"]*"|'[^']*'|[^,]+)/g)?.map((tag) => tag.trim().replace(/^['"]|['"]$/g, "")).filter(Boolean) ?? [];
    }
    const remaining = content.slice(frontMatter[0].length);
    body = wrappedHeading ? `${wrappedHeading}\n\n${remaining}` : remaining;
  } else {
    const rawTags = body.match(/^Tags\s*:\s*(.+)$/im)?.[1];
    if (rawTags) {
      tags = rawTags.split(",").map((tag) => tag.trim()).filter(Boolean);
      body = body.replace(/^Tags\s*:\s*.*(?:\r?\n|$)/im, "");
    }
  }
  body = removeHtmlComments(body);
  return { body, tags };
}

export function stripMarkdown(markdown: string): string {
  return markdown
    .replace(/!\[([^\]]*)\]\([^)]+\)/g, "$1")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/`{1,3}([^`]+)`{1,3}/g, "$1")
    .replace(/^\s{0,3}#{1,6}\s+/gm, "")
    .replace(/[*_~>|]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function firstParagraph(markdown: string): string {
  const paragraph = markdown.split(/\r?\n\s*\r?\n/).find((part) => {
    const value = part.trim();
    return value && !value.startsWith("#") && !value.startsWith("```") && !value.startsWith("<");
  }) ?? "";
  return stripMarkdown(paragraph).slice(0, 320);
}

export function readingTime(markdown: string): number {
  const words = stripMarkdown(markdown).match(/[\p{L}\p{N}’'-]+/gu)?.length ?? 0;
  return Math.max(1, Math.ceil(words / 200));
}

export function slugHeading(text: string): string {
  return text.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "");
}
