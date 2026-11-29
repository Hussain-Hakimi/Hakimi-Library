import Link from "next/link";
import { BookCard } from "@/components/catalog/book-card";
import { getBooks, getCategories } from "@/lib/catalog";

type Props = { searchParams: Promise<{ search?: string; category?: string; language?: string; ordering?: string }> };

export default async function BooksPage({ searchParams }: Props) {
  const params = await searchParams;
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => Boolean(value)) as [string, string][]).toString();
  const [books, categories] = await Promise.all([getBooks(query), getCategories()]);
  return <section className="catalog-page container"><p className="eyebrow">مجموعهٔ کتابخانه</p><h1>کتاب‌ها را کشف کنید</h1><form className="catalog-filters"><label><span>جست‌وجو</span><input name="search" defaultValue={params.search} placeholder="عنوان، نویسنده یا موضوع" /></label><label><span>دسته‌بندی</span><select name="category" defaultValue={params.category}><option value="">همهٔ دسته‌ها</option>{categories?.map(category => <option key={category.slug} value={category.slug}>{category.name}</option>)}</select></label><label><span>زبان</span><select name="language" defaultValue={params.language}><option value="">همهٔ زبان‌ها</option><option value="fa">دری / فارسی</option><option value="en">English</option></select></label><label><span>ترتیب</span><select name="ordering" defaultValue={params.ordering ?? "newest"}><option value="newest">تازه‌ترین</option><option value="title">الفبایی</option><option value="popular">محبوب‌ترین</option></select></label><button className="button primary">اعمال</button></form>{books ? books.results.length ? <div className="book-grid">{books.results.map(book => <BookCard key={book.slug} book={book} />)}</div> : <div className="catalog-empty"><h2>کتابی پیدا نشد</h2><p>جست‌وجو یا فیلترهای خود را تغییر دهید.</p></div> : <div className="catalog-empty"><h2>فهرست موقتاً در دسترس نیست</h2><p>اتصال به کتابخانه در حال بررسی است. لطفاً دوباره تلاش کنید.</p></div>}</section>;
}
