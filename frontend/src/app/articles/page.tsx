import Link from "next/link";
import { categoryLabel } from "@/i18n/category-label";
import { cookies } from "next/headers";
import { getArticleCategories, getArticles } from "@/lib/articles";

type Props = { searchParams: Promise<{ search?: string; category?: string; language?: string }> };

export default async function ArticlesPage({ searchParams }: Props) {
  const params = await searchParams;
  const en = (await cookies()).get("hakimi-library-locale")?.value === "en";
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => Boolean(value)) as [string, string][]).toString();
  const [articles, categories] = await Promise.all([getArticles(query), getArticleCategories()]);
  const categoryName = (category: { name: string; name_en?: string; name_fa?: string }) =>
    categoryLabel(category, en ? "en" : "fa");

  return (
    <section className="articles-page container">
      <p className="eyebrow">{en ? "Knowledge and ideas" : "دانش و اندیشه"}</p>
      <h1>{en ? "Articles" : "مقاله‌ها"}</h1>
      <form className="article-filters">
        <label><span>{en ? "Search" : "جست‌وجو"}</span><input name="search" defaultValue={params.search} placeholder={en ? "Title or topic" : "عنوان یا موضوع"} /></label>
        <label><span>{en ? "Category" : "دسته‌بندی"}</span><select name="category" defaultValue={params.category}><option value="">{en ? "All categories" : "همهٔ دسته‌ها"}</option>{categories?.map(category => <option key={category.slug} value={category.slug}>{categoryName(category)}</option>)}</select></label>
        <label><span>{en ? "Language" : "زبان"}</span><select name="language" defaultValue={params.language}><option value="">{en ? "All languages" : "همهٔ زبان‌ها"}</option><option value="fa">{en ? "Persian / Dari" : "دری / فارسی"}</option><option value="en">English</option></select></label>
        <button className="button primary">{en ? "Apply" : "اعمال"}</button>
      </form>
      {articles ? (articles.results.length ? (
        <div className="article-grid">
          {articles.results.map(article => (
            <Link className="article-card" key={article.slug} href={`/articles/${article.slug}`}>
              <div className="article-cover">{article.cover_image_url ? <img src={article.cover_image_url} alt="" loading="lazy" /> : <span>{categoryName(article.category)}</span>}</div>
              <p className="article-meta">{categoryName(article.category)}{article.featured ? (en ? " · Featured" : " · ویژه") : ""}</p>
              <h2>{article.title}</h2>
              {article.excerpt ? <p>{article.excerpt}</p> : null}
            </Link>
          ))}
        </div>
      ) : <div className="catalog-empty"><h2>{en ? "No articles yet" : "هنوز مقاله‌ای منتشر نشده است"}</h2><p>{en ? "Published articles will appear here." : "مقاله‌های منتشرشده در اینجا نمایش داده می‌شوند."}</p></div>
      ) : <div className="catalog-empty"><h2>{en ? "Articles are temporarily unavailable" : "مقاله‌ها موقتاً در دسترس نیستند"}</h2><p>{en ? "Please try again shortly." : "لطفاً کمی بعد دوباره تلاش کنید."}</p></div>}
    </section>
  );
}
