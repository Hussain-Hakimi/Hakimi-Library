import { cookies } from "next/headers";
import { categoryLabel as getCategoryLabel } from "@/i18n/category-label";
import { BookCard } from "@/components/catalog/book-card";
import { getBooks, getCategories } from "@/lib/catalog";

type Props = { searchParams: Promise<{ search?: string; category?: string; language?: string; ordering?: string }> };

export default async function BooksPage({ searchParams }: Props) {
  const params = await searchParams;
  const locale = (await cookies()).get("hakimi-library-locale")?.value === "en" ? "en" : "fa";
  const en = locale === "en";
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => Boolean(value)) as [string, string][]).toString();
  const [books, categories] = await Promise.all([getBooks(query), getCategories()]);
  const categoryLabel = (category: { name: string; name_en?: string; name_fa?: string }) =>
    getCategoryLabel(category, en ? "en" : "fa");
  return (
    <section className="catalog-page container">
      <p className="eyebrow">{en ? "Library collection" : "مجموعهٔ کتابخانه"}</p>
      <h1>{en ? "Discover books" : "کتاب‌ها را کشف کنید"}</h1>
      <form className="catalog-filters">
        <label><span>{en ? "Search" : "جست‌وجو"}</span><input name="search" defaultValue={params.search} placeholder={en ? "Title, author, or topic" : "عنوان، نویسنده یا موضوع"} /></label>
        <label><span>{en ? "Category" : "دسته‌بندی"}</span><select name="category" defaultValue={params.category}><option value="">{en ? "All categories" : "همهٔ دسته‌ها"}</option>{categories?.map(category => <option key={category.slug} value={category.slug}>{categoryLabel(category)}</option>)}</select></label>
        <label><span>{en ? "Language" : "زبان"}</span><select name="language" defaultValue={params.language}><option value="">{en ? "All languages" : "همهٔ زبان‌ها"}</option><option value="fa">{en ? "Persian / Dari" : "دری / فارسی"}</option><option value="en">English</option><option value="ar">{en ? "Arabic" : "عربی"}</option><option value="multi">{en ? "Multilingual" : "چندزبانه"}</option></select></label>
        <label><span>{en ? "Sort" : "ترتیب"}</span><select name="ordering" defaultValue={params.ordering ?? "newest"}><option value="newest">{en ? "Newest" : "تازه‌ترین"}</option><option value="title">{en ? "Alphabetical" : "الفبایی"}</option><option value="popular">{en ? "Popular" : "محبوب‌ترین"}</option></select></label>
        <button className="button primary">{en ? "Apply" : "اعمال"}</button>
      </form>
      {books ? books.results.length ? <div className="book-grid">{books.results.map(book => <BookCard key={book.slug} book={book} />)}</div> : <div className="catalog-empty"><h2>{en ? "No books found" : "کتابی پیدا نشد"}</h2><p>{en ? "Try changing your search or filters." : "جست‌وجو یا فیلترهای خود را تغییر دهید."}</p></div> : <div className="catalog-empty"><h2>{en ? "The catalog is temporarily unavailable" : "فهرست موقتاً در دسترس نیست"}</h2><p>{en ? "Please try again shortly." : "لطفاً کمی بعد دوباره تلاش کنید."}</p></div>}
    </section>
  );
}
