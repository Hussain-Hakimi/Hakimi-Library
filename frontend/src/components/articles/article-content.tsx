import type { ReactNode } from "react";

export function ArticleContent({
  content,
}: {
  content?: Record<string, unknown>;
}) {
  if (!content) return null;
  const nodes = Array.isArray(content.content)
    ? content.content as Array<Record<string, unknown>>
    : [];
  return <>{nodes.map((node, index) => <ContentNode key={index} node={node} />)}</>;
}

function ContentNode({ node }: { node: Record<string, unknown> }) {
  const type = node.type;
  const children = Array.isArray(node.content)
    ? node.content as Array<Record<string, unknown>>
    : [];
  if (type === "paragraph") {
    return <p>{children.map((child, index) => <InlineNode key={index} node={child} />)}</p>;
  }
  if (type === "heading") {
    const attrs = node.attrs as { level?: number } | undefined;
    const level = Math.min(6, Math.max(2, attrs?.level || 2));
    const HeadingTag = `h${level}` as "h2" | "h3" | "h4" | "h5" | "h6";
    return <HeadingTag>{children.map((child, index) => <InlineNode key={index} node={child} />)}</HeadingTag>;
  }
  if (type === "blockquote") {
    return <blockquote>{children.map((child, index) => <ContentNode key={index} node={child} />)}</blockquote>;
  }
  if (type === "bulletList") {
    return <ul>{children.map((child, index) => <ContentNode key={index} node={child} />)}</ul>;
  }
  if (type === "orderedList") {
    return <ol>{children.map((child, index) => <ContentNode key={index} node={child} />)}</ol>;
  }
  if (type === "listItem") {
    return <li>{children.map((child, index) => <ContentNode key={index} node={child} />)}</li>;
  }
  if (type === "image") {
    const attrs = node.attrs as { src?: string; alt?: string; title?: string } | undefined;
    if (!attrs?.src || !isSafeUrl(attrs.src)) return null;
    return (
      // eslint-disable-next-line @next/next/no-img-element
      <img src={attrs.src} alt={attrs.alt || ""} title={attrs.title} />
    );
  }
  if (children.length) {
    return <>{children.map((child, index) => <ContentNode key={index} node={child} />)}</>;
  }
  return null;
}

function InlineNode({ node }: { node: Record<string, unknown> }) {
  if (node.type !== "text") {
    return node.type === "hardBreak" ? <br /> : null;
  }
  const marks = Array.isArray(node.marks)
    ? node.marks as Array<{ type?: string; attrs?: Record<string, string> }>
    : [];
  let text: ReactNode = typeof node.text === "string" ? node.text : "";
  if (marks.some((mark) => mark.type === "bold")) text = <strong>{text}</strong>;
  if (marks.some((mark) => mark.type === "italic")) text = <em>{text}</em>;
  const link = marks.find((mark) => mark.type === "link");
  if (link?.attrs?.href && isSafeUrl(link.attrs.href)) {
    text = <a href={link.attrs.href} rel="noreferrer">{text}</a>;
  }
  return text;
}

function isSafeUrl(value: string) {
  const normalized = value.trim().toLowerCase();
  return (
    value.startsWith("/") && !value.startsWith("//") && !value.startsWith("/\\") && !value.includes("\\")
  ) || normalized.startsWith("https://") ||
    normalized.startsWith("http://") ||
    normalized.startsWith("mailto:");
}
