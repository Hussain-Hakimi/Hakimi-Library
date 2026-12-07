import Link from "next/link";
import { getArticleCategories, getArticles } from "@/lib/articles";

type Props = {
  searchParams: Promise<{
    search?: string;
    category?: string;
    language?: string;
  }>;
};

export default async function ArticlesPage({ searchParams }: Props) {
  const params = await searchParams;
  const query = new URLSearchParams(
    Object.entries(params).filter(([, value]) => Boolean(value)) as [
      string,
      string,
    ][],
  ).toString();
  const [articles, categories] = await Promise.all([
    getArticles(query),
    getArticleCategories(),
  ]);

  return (
    <section className="articles-page container">
      <p className="eyebrow">Knowledge and ideas</p>
      <h1>Articles</h1>
      <form className="article-filters">
        <label>
          <span>Search</span>
          <input
            name="search"
            defaultValue={params.search}
            placeholder="Title or topic"
          />
        </label>
        <label>
          <span>Category</span>
          <select name="category" defaultValue={params.category}>
            <option value="">All categories</option>
            {categories?.map((category) => (
              <option key={category.slug} value={category.slug}>
                {category.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>Language</span>
          <select name="language" defaultValue={params.language}>
            <option value="">All languages</option>
            <option value="fa">Persian / Dari</option>
            <option value="en">English</option>
          </select>
        </label>
        <button className="button primary">Apply</button>
      </form>
      {articles ? (
        articles.results.length ? (
          <div className="article-grid">
            {articles.results.map((article) => (
              <Link
                className="article-card"
                key={article.slug}
                href={`/articles/${article.slug}`}
              >
                <div className="article-cover">
                  {article.cover_image_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={article.cover_image_url}
                      alt=""
                      loading="lazy"
                    />
                  ) : (
                    <span>{article.category.name}</span>
                  )}
                </div>
                <p className="article-meta">
                  {article.category.name}
                  {article.featured ? " · Featured" : ""}
                </p>
                <h2>{article.title}</h2>
                {article.excerpt ? <p>{article.excerpt}</p> : null}
              </Link>
            ))}
          </div>
        ) : (
          <div className="catalog-empty">
            <h2>No articles yet</h2>
            <p>Published articles will appear here.</p>
          </div>
        )
      ) : (
        <div className="catalog-empty">
          <h2>Articles are temporarily unavailable</h2>
          <p>Please try again shortly.</p>
        </div>
      )}
    </section>
  );
}
