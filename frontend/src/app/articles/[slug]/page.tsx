import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { cookies } from "next/headers";
import { categoryLabel } from "@/i18n/category-label";
import { ArticleContent } from "@/components/articles/article-content";
import { getArticle, getArticles } from "@/lib/articles";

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
    twitter: {
      card: article.cover_image_url ? "summary_large_image" : "summary",
      title,
      description,
      images: article.cover_image_url ? [article.cover_image_url] : undefined,
    },
  };
}

export default async function ArticleDetailPage({ params }: Props) {
  const { slug } = await params;
  const article = await getArticle(slug);
  if (!article) notFound();

  const en = (await cookies()).get("hakimi-library-locale")?.value === "en";
  const categoryName = (category: { name: string; name_en?: string; name_fa?: string }) => categoryLabel(category, en ? "en" : "fa");
  const [relatedResponse] = await Promise.all([
    getArticles(`category=${encodeURIComponent(article.category.slug)}&page_size=4`),
  ]);
  const related = relatedResponse?.results.filter((item) => item.slug !== slug).slice(0, 3) ?? [];
  const wordCount = countWords(article.content);
  const readingTime = Math.max(1, Math.ceil(wordCount / 220));
  const publishedDate = article.published_at
    ? new Date(article.published_at).toLocaleDateString(en ? "en" : "fa-IR")
    : null;
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
  const articleUrl = new URL(`/articles/${article.slug}`, siteUrl).toString();
  const coverImage = article.cover_image_url
    ? new URL(article.cover_image_url, siteUrl).toString()
    : undefined;

  return (
    <article className="article-detail container">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify({
            "@context": "https://schema.org",
            "@type": "Article",
            headline: article.title,
            description: article.seo_description || article.excerpt,
            datePublished: article.published_at,
            dateModified: article.updated_at,
            author: { "@type": "Person", name: article.author },
            image: coverImage,
            mainEntityOfPage: articleUrl,
          }).replace(/</g, "\\u003c"),
        }}
      />
      <header>
        <p className="eyebrow">{categoryName(article.category)}</p>
        <h1>{article.title}</h1>
        {article.excerpt ? <p className="article-lead">{article.excerpt}</p> : null}
        <div className="article-byline">
          {article.author ? <span>{article.author}</span> : null}
          {publishedDate ? <time>{publishedDate}</time> : null}
          <span>{en ? `${readingTime} min read` : `${readingTime} دقیقه مطالعه`}</span>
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
        <ArticleContent content={article.content} />
      </div>
      {article.tags.length > 0 && (
        <div className="article-tags" aria-label={en ? "Article tags" : "برچسب‌های مقاله"}>
          {article.tags.map((tag) => <span key={tag.slug}>{tag.name}</span>)}
        </div>
      )}
      {related.length > 0 && (
        <section className="related-articles">
          <h2>{en ? "Related articles" : "مقاله‌های مرتبط"}</h2>
          <div className="related-article-grid">
            {related.map((item) => (
              <a key={item.slug} href={`/articles/${item.slug}`}>
                <span>{categoryName(item.category)}</span>
                <strong>{item.title}</strong>
                {item.excerpt && <small>{item.excerpt}</small>}
              </a>
            ))}
          </div>
        </section>
      )}
    </article>
  );
}

function countWords(value: unknown): number {
  if (!value || typeof value !== "object") return 0;
  if (Array.isArray(value)) return value.reduce((count, item) => count + countWords(item), 0);
  const record = value as Record<string, unknown>;
  const ownWords = typeof record.text === "string"
    ? record.text.trim().split(/\s+/).filter(Boolean).length
    : 0;
  return ownWords + Object.values(record).reduce<number>(
    (count, item) => count + countWords(item),
    0,
  );
}
