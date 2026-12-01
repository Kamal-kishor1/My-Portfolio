import { useEffect, useState, type ReactNode } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";
import rehypeSanitize, { defaultSchema } from "rehype-sanitize";

type MathPlugins = { remarkMath: (typeof import("remark-math"))["default"]; rehypeKatex: (typeof import("rehype-katex"))["default"] };

function plainText(children: ReactNode): string {
  if (typeof children === "string" || typeof children === "number") return String(children);
  if (Array.isArray(children)) return children.map(plainText).join("");
  if (children && typeof children === "object" && "props" in children) return plainText((children as { props?: { children?: ReactNode } }).props?.children);
  return "";
}

function headingId(children: ReactNode): string {
  return plainText(children).toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "");
}

function MermaidDiagram({ chart }: { chart: string }) {
  const [svg, setSvg] = useState("");
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let cancelled = false;
    import("mermaid").then(async ({ default: mermaid }) => {
      mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "dark", layout: "dagre" });
      const rendered = await mermaid.render(`diagram-${Math.random().toString(36).slice(2)}`, chart);
      if (!cancelled) setSvg(rendered.svg);
    }).catch(() => { if (!cancelled) setFailed(true); });
    return () => { cancelled = true; };
  }, [chart]);
  if (failed) return <pre className="overflow-x-auto rounded-lg border border-[var(--color-border)] p-4 text-sm"><code>{chart}</code></pre>;
  return <div className="blog-wide my-8 flex min-h-24 w-full justify-center overflow-x-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-4" aria-label="Mermaid diagram">{svg ? <div dangerouslySetInnerHTML={{ __html: svg }} /> : <span className="sr-only">Loading diagram</span>}</div>;
}

const safeSchema = {
  ...defaultSchema,
  tagNames: [...(defaultSchema.tagNames ?? []), "details", "summary"],
  attributes: { ...defaultSchema.attributes, details: ["open"], summary: [] },
};

const components: Components = {
  a({ href, children, ...props }) {
    if (href?.toLowerCase().startsWith("file:///")) return <span className="text-[var(--color-text-muted)]" title="Local file link is not available on the web">{children}</span>;
    return <a href={href} {...props}>{children}</a>;
  },
  table({ children }) {
    return <div className="blog-wide my-8 overflow-x-auto rounded-lg border border-[var(--color-border)]"><table className="my-0 min-w-[640px] border-collapse text-sm">{children}</table></div>;
  },
  th({ children }) { return <th className="border-b border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-3 text-left font-semibold">{children}</th>; },
  td({ children }) { return <td className="border-b border-[var(--color-border)] px-4 py-3 align-top">{children}</td>; },
  pre({ children }) { return <pre className="blog-wide my-8 overflow-x-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-5 text-sm leading-relaxed">{children}</pre>; },
  code({ className, children, ...props }) {
    const source = String(children).replace(/\n$/, "");
    if (className?.split(" ").includes("language-mermaid")) return <MermaidDiagram chart={source} />;
    return <code className={className} {...props}>{children}</code>;
  },
  h2({ children }) { return <h2 id={headingId(children)} className="scroll-mt-24">{children}</h2>; },
  h3({ children }) { return <h3 id={headingId(children)} className="scroll-mt-24">{children}</h3>; },
};

export default function MarkdownArticle({ content }: { content: string }) {
  const [mathPlugins, setMathPlugins] = useState<MathPlugins | null>(null);
  const needsMath = /\$\$|(^|[^\\])\$(?!\s)[^\n$]+\$|\\\(|\\\[/.test(content);
  const webSafeContent = content.replace(/\[([^\]]+)\]\(file:\/\/\/[^)]+\)/gi, "$1");
  useEffect(() => {
    if (!needsMath) { setMathPlugins(null); return; }
    let cancelled = false;
    Promise.all([import("remark-math"), import("rehype-katex"), import("katex/dist/katex.min.css")]).then(([remark, rehype]) => {
      if (!cancelled) setMathPlugins({ remarkMath: remark.default, rehypeKatex: rehype.default });
    });
    return () => { cancelled = true; };
  }, [needsMath]);
  const plugins = mathPlugins ? [remarkGfm, mathPlugins.remarkMath] : [remarkGfm];
  const rehypePlugins = mathPlugins ? [[rehypeRaw], [rehypeSanitize, safeSchema], [mathPlugins.rehypeKatex]] : [[rehypeRaw], [rehypeSanitize, safeSchema]];
  return <ReactMarkdown remarkPlugins={plugins} rehypePlugins={rehypePlugins as never} components={components}>{webSafeContent}</ReactMarkdown>;
}
