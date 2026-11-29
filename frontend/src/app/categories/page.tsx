import Link from "next/link";
import { getCategories } from "@/lib/catalog";

export default async function CategoriesPage() { const categories = await getCategories(); return <section className="categories-page container"><p className="eyebrow">مرور موضوعی</p><h1>دسته‌بندی‌ها</h1>{categories?.length ? <div className="category-grid">{categories.map(category => <Link key={category.slug} href={`/books?category=${category.slug}`}><span>{category.book_count ?? 0} کتاب</span><h2>{category.name}</h2><p>{category.description}</p></Link>)}</div> : <div className="catalog-empty"><h2>دسته‌بندی‌ای برای نمایش نیست</h2><p>با انتشار آثار تأییدشده، دسته‌بندی‌ها در اینجا ظاهر می‌شوند.</p></div>}</section>; }
