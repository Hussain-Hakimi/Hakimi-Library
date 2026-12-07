import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getArticle } from "@/lib/articles";

type Props = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const article = await getArticle(slug);
  if (!article) return { title: "Article not found" };
  const title = article.seo_title || article.title;
  const description = article.seo_description || article.excerpt;
  return {
    title,
    description,
    alternates: { canonical: `/articles/${slug}` },
    openGraph: {
      title,
      description,
      type: "article",
      images: article.cover_image_url ? [article.cover_image_url] : undefined,
    },
  };
}

export default async function ArticleDetailPage({ params }: Props) {
  const { slug } = await params;
  const article = await getArticle(slug);
  if (!article) notFound();

  const text = JSON.stringify(article.content ?? {});
  const wordCount = text
    .replace(/[{}"]/g, " ")
    .replace(/[[\],]/g, " ")
    .split(/\s+/)
    .filter(Boolean).length;
  const readingTime = Math.max(1, Math.ceil(wordCount / 220));
  const publishedDate = article.published_at
    ? new Date(article.published_at).toLocaleDateString("en")
    : null;

  return (
    <article className="article-detail container">
      <header>
        <p className="eyebrow">{article.category.name}</p>
        <h1>{article.title}</h1>
        {article.excerpt ? <p className="article-lead">{article.excerpt}</p> : null}
        <div className="article-byline">
          {article.author ? <span>{article.author}</span> : null}
          {publishedDate ? <time>{publishedDate}</time> : null}
          <span>{readingTime} min read</span>
        </div>
      </header>
      {article.cover_image_url ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          className="article-detail-cover"
          src={article.cover_image_url}
          alt=""
        />
      ) : null}
      <div className="article-prose">
        <ContentDocument content={article.content} />
      </div>
    </article>
  );
}

function ContentDocument({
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
    if (!attrs?.src) return null;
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
  if (node.type === "text") {
    let text: React.ReactNode = typeof node.text === "string" ? node.text : "";
    const marks = Array.isArray(node.marks)
      ? node.marks as Array<{ type?: string; attrs?: Record<string, string> }>
      : [];
    if (marks.some((mark) => mark.type === "bold")) text = <strong>{text}</strong>;
    if (marks.some((mark) => mark.type === "italic")) text = <em>{text}</em>;
    const link = marks.find((mark) => mark.type === "link");
    if (link?.attrs?.href) text = <a href={link.attrs.href}>{text}</a>;
    return text;
  }
  if (node.type === "hardBreak") return <br />;
  return null;
}
